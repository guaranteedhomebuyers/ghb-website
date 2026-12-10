# Guaranteed Home Buyers website

The website for Guaranteed Home Buyers (guaranteedhomebuyers.net), cash home buyers across Colorado.

## How it is built

- `build.py` holds every page: the home page, one page per Colorado city, the `/colorado/` city list, `sitemap.xml` and `robots.txt`. Run `python3 build.py` and it writes the finished site into `public/`.
- `public/` is what Vercel serves. It is committed, so Vercel does not need to build anything.
- `api/lead.js` receives the form and puts each lead into GoHighLevel with the tag `website lead`. GoHighLevel then sends the text and email alert.

## Settings in Vercel (never in this repo)

- `GHL_TOKEN`: the GoHighLevel private integration token.
- `GHL_LOCATION_ID`: the GoHighLevel location (sub account) id.

This repo is public. Never put a key, token or password in any file here.

## Photos

Public domain, from Wikimedia Commons:

- `assets/skyline.webp`: "Denver Skyline (15242286069).jpg", USFWS Mountain-Prairie.
- `assets/house.webp`: Kevin's own photo of a house they bought (sent 2026-12-10), used in the "Life happens" section.
- `assets/street.webp` (no longer on the home page): "Houses in the Third Street Residential District, Durango, Colorado", Carol M. Highsmith, Library of Congress.
- `assets/frontrange.webp`: "Mountains viewed from Westminster.jpg", Nyttend.
