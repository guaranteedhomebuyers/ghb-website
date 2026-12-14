/* Guaranteed Home Buyers: lead form.

   On submit the form posts the lead to LEAD_URL: for now the same lead
   function (api/lead.js) running on Solumbra's Vercel as project ghb-lead,
   because the keys cannot be set in this project's Vercel yet. To move it
   home, add GHL_TOKEN and GHL_LOCATION_ID in this project's Vercel and set
   LEAD_URL back to '/api/lead'. That function puts the lead into GoHighLevel, where Kevin gets
   his text and email alert. No key ever sits in this page.
   Spam guard: a hidden "website" field people never see, and the time the
   page was opened (bots submit in under a few seconds). */
(function () {
  var PHONE = '(720) 352-0848', TEL = '+17203520848';
  var opened = Date.now();
  var LEAD_URL = 'https://ghb-lead.vercel.app/api/lead';
  function val(form, name) {
    var el = form.elements[name];
    if (!el) return '';
    if (el.length !== undefined && el.tagName !== 'SELECT') {
      for (var i = 0; i < el.length; i++) if (el[i].checked) return el[i].value;
      return '';
    }
    return (el.value || '').trim();
  }
  document.querySelectorAll('.offer form').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var ok = true;
      form.querySelectorAll('[required]').forEach(function (el) {
        var bad = !el.value.trim() || (el.type === 'email' && !/^\S+@\S+\.\S+$/.test(el.value)) ||
          (el.type === 'tel' && el.value.replace(/\D/g, '').length < 10);
        el.setAttribute('aria-invalid', bad ? 'true' : 'false');
        if (bad && ok) { el.focus(); ok = false; }
      });
      var msg = form.querySelector('.err');
      if (!ok) { msg.textContent = 'Please check the fields marked in red.'; return; }
      msg.textContent = '';
      var lead = {
        name: val(form, 'name'), phone: val(form, 'phone'), email: val(form, 'email'),
        address: val(form, 'address'), situation: val(form, 'situation'), timeline: val(form, 'timeline'),
        website: val(form, 'website'), page: location.pathname, ms: Date.now() - opened,
        sms_offer: !!(form.elements.sms_offer && form.elements.sms_offer.checked),
        sms_marketing: !!(form.elements.sms_marketing && form.elements.sms_marketing.checked)
      };
      var btn = form.querySelector('button[type=submit]');
      btn.disabled = true;
      var label = btn.textContent;
      btn.textContent = 'Sending...';
      fetch(LEAD_URL, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(lead) })
        .then(function (r) { if (!r.ok) throw new Error('status ' + r.status); return r.json(); })
        .then(function () {
          var box = form.closest('.offer');
          var first = lead.name.split(' ')[0];
          var who = box.querySelector('[data-first]');
          if (who) who.textContent = first ? ', ' + first : '';
          box.classList.add('is-done');
          var done = box.querySelector('.done');
          done.setAttribute('tabindex', '-1');
          done.focus();
          if (window.gtag) window.gtag('event', 'generate_lead', { page_path: lead.page });
        })
        .catch(function () {
          msg.innerHTML = 'Sorry, that did not go through. Please call us at <a href="tel:' + TEL + '">' + PHONE + '</a> and we will help you right away.';
        })
        .then(function () { btn.disabled = false; btn.textContent = label; });
    });
  });
})();
