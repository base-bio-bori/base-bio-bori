# Security policy / Política de seguridad

base-bio-bori (basebiobori.org) is a static website and a catalog of links. It has no
accounts, no logins, no database, no forms that send data to us, and no cookies. Still,
mistakes happen, and some are about safety rather than code.

*base-bio-bori es un sitio estático y un catálogo de enlaces: sin cuentas, sin base de
datos, sin cookies. Si encuentras un problema de seguridad, avísanos en privado como se
explica abajo, en español o en inglés.*

## What to report

- **A way to run code on the site or change what it shows** (cross-site scripting, a
  page that can be framed or altered, a link that points somewhere harmful).
- **A sensitive species' location shown more precisely than it should be.** The site
  generalises species that are threatened (IUCN CR/EN/VU, ESA, DRNA Regulation 6766, the
  draft Wildlife Action Plan) to blocks of about 10 km. If any page, file in `site/data/`,
  or combination of them lets someone narrow that down, treat it as a security problem
  and report it privately. Please don't post the details in a public issue.
- **A secret committed to the repository** (an API token, a password, a private key).
- **A catalog link that leads to malware or phishing**, or a dataset home that has been
  taken over.

Broken links, wrong metadata and other ordinary bugs: open a normal
[issue](https://github.com/base-bio-bori/base-bio-bori/issues).

## How to report

Use GitHub's private reporting: go to the repository's **Security** tab and choose
**Report a vulnerability**
(<https://github.com/base-bio-bori/base-bio-bori/security/advisories/new>). Only the
maintainers see the report.

Tell us what you found, where (page, file or catalog entry), and how to see it. You don't
need to prove it can be exploited.

## What happens next

- We reply within **10 working days**.
- We fix it, or explain why we won't, and tell you when the fix is live.
- We credit you in the fix, unless you'd rather we didn't.
- Please give us a reasonable time to fix it before telling anyone else.

We don't run a bug bounty. Please don't test by overloading the site, and don't
download data in bulk from the services the catalog links to: they belong to others.

## What the site does to protect visitors

- Every response carries a Content Security Policy and related headers, set in
  [`site/_headers`](site/_headers): scripts only from basebiobori.org, no framing by other
  sites, and outside connections only to GBIF's API.
- Fonts are self-hosted; no analytics, trackers or third-party scripts. See the privacy
  section of the [about page](https://basebiobori.org/acerca/).
- Pull requests that change the catalog are checked against its data dictionary
  ([`.github/workflows/check-catalog.yml`](.github/workflows/check-catalog.yml)).
- Pull requests that change the site are checked by
  [`.github/workflows/check-site.yml`](.github/workflows/check-site.yml): the site stays static (no Worker code,
  so heavy use can't run up a bill), the headers stay, the open API's files match their checksums, species files
  carry no places and place files no species, and no dataset text reads like an instruction to an AI assistant.
- The open API (`/api/v1/`, `/llms.txt`) is plain files. Dataset titles, keywords and authors come from other
  repositories: they are cleaned and screened before publishing, and the guide tells assistants to treat them as
  data. **A dataset text that tries to instruct an AI assistant is a security problem: report it privately.**
- GitHub secret scanning and push protection are on: a push that contains a known kind of
  token or key is blocked. Dependabot alerts and security updates are on.
- Maintainer accounts on GitHub and Cloudflare use two-factor authentication.

## Supported versions

Only the live site and the `main` branch. Older catalog versions stay citable, but fixes
go into the next version.
