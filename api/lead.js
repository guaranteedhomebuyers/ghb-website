// POST /api/lead: takes one lead from the site form and puts it in GoHighLevel.
// Env (set in Vercel, never in this repo): GHL_TOKEN, GHL_LOCATION_ID.
// GoHighLevel then sends Kevin the text and email alert from its own workflow
// (trigger: contact tag "website lead").

const GHL = 'https://services.leadconnectorhq.com';
const PIPELINE_ID = 'h064JAYTWySGfUKx1YHN'; // Marketing Pipeline
const STAGE_NEW_LEAD = '268bc4d2-72f1-4cdd-8bd1-dca7de9738f9'; // New Lead

function clean(v, max) {
  return String(v == null ? '' : v).replace(/[\u0000-\u001f]/g, ' ').trim().slice(0, max);
}

module.exports = async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ ok: false, error: 'Use POST' });
  }

  let b = req.body;
  if (typeof b === 'string') { try { b = JSON.parse(b); } catch (e) { b = {}; } }
  b = b || {};

  // Spam: the hidden field is filled, or the form was sent too fast to be a person.
  // Answer "ok" so the bot learns nothing, but save nothing.
  if (clean(b.website, 200) || (Number(b.ms) > 0 && Number(b.ms) < 2500)) {
    return res.status(200).json({ ok: true });
  }

  const lead = {
    name: clean(b.name, 120),
    phone: clean(b.phone, 40),
    email: clean(b.email, 160),
    address: clean(b.address, 240),
    situation: clean(b.situation, 80),
    timeline: clean(b.timeline, 60),
    page: clean(b.page, 200) || '/',
  };

  const digits = lead.phone.replace(/\D/g, '');
  if (!lead.name || digits.length < 10 || !/^\S+@\S+\.\S+$/.test(lead.email) || !lead.address) {
    return res.status(400).json({ ok: false, error: 'Missing or invalid fields' });
  }

  const token = process.env.GHL_TOKEN;
  const locationId = process.env.GHL_LOCATION_ID;
  if (!token || !locationId) {
    console.error('lead: GHL_TOKEN or GHL_LOCATION_ID is not set');
    return res.status(500).json({ ok: false, error: 'Not configured' });
  }

  const parts = lead.name.split(/\s+/);
  const phone = digits.length === 10 ? '+1' + digits : (digits.length === 11 && digits[0] === '1' ? '+' + digits : lead.phone);
  const headers = {
    Authorization: 'Bearer ' + token,
    Version: '2021-07-28',
    'Content-Type': 'application/json',
    Accept: 'application/json',
  };

  try {
    const up = await fetch(GHL + '/contacts/upsert', {
      method: 'POST',
      headers,
      body: JSON.stringify({
        locationId,
        firstName: parts[0],
        lastName: parts.slice(1).join(' ') || undefined,
        name: lead.name,
        email: lead.email,
        phone,
        address1: lead.address,
        source: 'Website',
        tags: ['website lead'],
        // Kevin's custom fields, so the alert email can show the answers.
        customFields: [
          { key: 'seller_situation', field_value: lead.situation || 'not given' },
          { key: 'sell_timeline', field_value: lead.timeline || 'not given' },
          { key: 'lead_page', field_value: lead.page },
        ],
      }),
    });
    const data = await up.json().catch(() => ({}));
    if (!up.ok) {
      console.error('lead: upsert failed', up.status, JSON.stringify(data).slice(0, 500));
      return res.status(502).json({ ok: false, error: 'CRM error' });
    }
    const id = data && data.contact && data.contact.id;

    // A note on the contact with every answer and the page the lead came from.
    if (id) {
      const body = [
        'New website lead',
        'Property: ' + lead.address,
        'Situation: ' + (lead.situation || 'not given'),
        'Wants to sell: ' + (lead.timeline || 'not given'),
        'Came from page: ' + lead.page,
      ].join('\n');
      await fetch(GHL + '/contacts/' + id + '/notes', { method: 'POST', headers, body: JSON.stringify({ body }) })
        .catch((e) => console.error('lead: note failed', e && e.message));

      // A deal in Kevin's "Marketing Pipeline", stage "New Lead". The IDs are not secret.
      // A repeat lead with an open deal already is left alone (GHL refuses the duplicate).
      await fetch(GHL + '/opportunities/', {
        method: 'POST',
        headers,
        body: JSON.stringify({
          locationId,
          pipelineId: PIPELINE_ID,
          pipelineStageId: STAGE_NEW_LEAD,
          contactId: id,
          name: lead.name + ' · ' + lead.address,
          status: 'open',
          source: 'Website',
        }),
      })
        .then(async (r) => { if (!r.ok) console.error('lead: opportunity failed', r.status, (await r.text()).slice(0, 300)); })
        .catch((e) => console.error('lead: opportunity failed', e && e.message));
    }

    return res.status(200).json({ ok: true });
  } catch (e) {
    console.error('lead: request failed', e && e.message);
    return res.status(502).json({ ok: false, error: 'CRM unreachable' });
  }
};
