"""Privacy policy, terms of use, contact page. Imported by build.py.
Edit the text here; dates update when you change LAST_UPDATED."""

LAST_UPDATED = "8 December 2026"


def privacy(site, base, email):
    return f"""<section class="subhero"><div class="wrap"><h1>Privacy policy</h1><p class="lead">Last updated {LAST_UPDATED}</p></div></section>
<div class="wrap prose-page">
<p>This policy explains what information {site} ({base}) collects, why, and the choices you have. We keep data collection to the minimum needed to run the site.</p>

<h2>Who is responsible</h2>
<p>{site} is run by an independent researcher. For any privacy question or request, email <a href="mailto:{email}">{email}</a>.</p>

<h2>Information we collect</h2>
<ul>
<li><strong>When you browse:</strong> our hosting provider, Cloudflare, processes technical data such as your IP address, browser type and the pages you request, to deliver the site and protect it from attacks. We see only anonymous, aggregated statistics (for example, the number of visits per page). We do not use this data to identify you.</li>
<li><strong>When you subscribe to our newsletter:</strong> your email address, used only to send you new positions. Every email has an unsubscribe link.</li>
<li><strong>When you order a service or contact us:</strong> your name, email address, the documents you choose to share (such as your CV) and your message. We use them only to deliver the service you asked for and to reply to you.</li>
<li><strong>Payments:</strong> handled by our payment provider (Stripe). We never see or store your card details.</li>
</ul>
<p>We do not ask for, and you should not send us, sensitive information such as passport numbers or health data.</p>

<h2>Cookies and advertising</h2>
<p>A full list of the cookies we use, and how to change your choice, is in our <a href="cookies.html">cookie policy</a>.</p>
<p>The site itself works without tracking cookies. Your filter choices and your cookie choice are stored in your own browser only.</p>
<p>We use or may use Google AdSense to show advertisements. When ads are shown:</p>
<ul>
<li>Third-party vendors, including Google, use cookies to serve ads based on your previous visits to this website or other websites.</li>
<li>Google's use of advertising cookies enables it and its partners to serve ads to you based on your visits to this site and/or other sites on the internet.</li>
<li>You may opt out of personalised advertising by visiting <a href="https://adssettings.google.com" rel="noopener" target="_blank">Google Ads Settings</a>. You can also opt out of some third-party vendors' use of cookies for personalised advertising at <a href="https://www.aboutads.info/choices/" rel="noopener" target="_blank">www.aboutads.info</a>.</li>
<li>Advertising is loaded only if you choose <strong>Accept all</strong> in our cookie banner. If you choose <strong>Reject all</strong> or <strong>Essential only</strong>, no advertising cookies are set. You can change your choice at any time with the <strong>Cookie settings</strong> link at the bottom of every page.</li>
</ul>
<p>Learn more in <a href="https://policies.google.com/technologies/partner-sites" rel="noopener" target="_blank">how Google uses information from sites that use its services</a>.</p>

<h2>Other services we use</h2>
<ul>
<li><strong>Cloudflare</strong> (hosting, security, privacy-friendly visitor statistics)</li>
<li><strong>Google Fonts</strong> (text fonts loaded from Google's servers)</li>
<li><strong>Google AdSense</strong> (advertising, once active)</li>
<li><strong>Stripe</strong> (payments for services)</li>
<li>An email newsletter and form provider, if you subscribe or use our forms</li>
</ul>
<p>Each provider handles data under its own privacy policy. Some are based outside the European Union and use legally recognised safeguards for international transfers.</p>

<h2>Why we may use your data (legal basis)</h2>
<p>We process your data to deliver a service you requested (contract), to run and secure the site (legitimate interest), and for newsletters and personalised ads only with your consent, which you can withdraw at any time.</p>

<h2>How long we keep it</h2>
<p>Service documents are deleted within 90 days after delivery unless you ask us to keep them. Order and payment records are kept as long as tax law requires. Newsletter addresses are kept until you unsubscribe.</p>

<h2>Your rights</h2>
<p>You can ask to see, correct, delete or receive a copy of your personal data, object to its use, or withdraw consent. Email <a href="mailto:{email}">{email}</a> and we will reply within 30 days. If you are in the EU, you also have the right to complain to your national data protection authority.</p>

<h2>Children</h2>
<p>This site is intended for university graduates and researchers. It is not directed at children under 16, and we do not knowingly collect their data.</p>

<h2>Changes</h2>
<p>We will update this page if our practices change, and show the new date at the top.</p>
</div>"""


def terms(site, base, email, cur):
    return f"""<section class="subhero"><div class="wrap"><h1>Terms of use</h1><p class="lead">Last updated {LAST_UPDATED}</p></div></section>
<div class="wrap prose-page">
<p>By using {site} ({base}) you agree to these terms. If you do not agree, please do not use the site.</p>

<h2>About the listings</h2>
<ul>
<li>We summarise publicly advertised PhD and postdoctoral positions in our own words and link to the official announcement. We are not the employer and take no part in any selection or hiring decision.</li>
<li>We check listings carefully, but details such as deadlines, salaries and eligibility can change or contain errors. The official announcement is always the final word. Always confirm details there before applying.</li>
<li>We do not charge applicants for listings and never ask for payment to apply for a position. If anyone claiming to be us asks for money to secure a position, it is a scam. Please report it to us.</li>
</ul>

<h2>Paid application services</h2>
<ul>
<li>Our CV review, cover letter, research proposal and application package services give feedback and writing help. They do not guarantee admission, an interview, funding or a job offer.</li>
<li>Delivery times start once payment is received and we have all the documents we need. If we expect a delay, we will tell you before the deadline.</li>
<li>Each service includes the number of revisions stated on the <a href="services.html">services page</a>.</li>
<li>You are responsible for the accuracy of the information in your documents. We will not invent qualifications, publications or experience.</li>
</ul>

<h2>Refund policy</h2>
<ul>
<li><strong>Before work starts:</strong> full refund on request.</li>
<li><strong>If we miss the promised delivery time</strong> without agreeing a new date with you: full refund on request.</li>
<li><strong>After delivery:</strong> if you are not satisfied, tell us within 7 days. We will revise the work once more free of charge; if that does not resolve it, we will offer a partial refund.</li>
<li>Refunds go back to the original payment method, normally within 10 working days. Prices are shown in euros ({cur}) and include any fees.</li>
</ul>
<p>To request a refund, email <a href="mailto:{email}">{email}</a> with your order details.</p>

<h2>Acceptable use</h2>
<p>Do not copy the site's content in bulk, scrape it automatically at a harmful rate, attempt to break its security, or use it for anything unlawful.</p>

<h2>Content and copyright</h2>
<p>Our summaries, guides and design belong to {site}. Facts about positions and the original announcements belong to the institutions that published them. If you represent an institution and want a listing corrected or removed, email us and we will act within two working days.</p>

<h2>Links to other websites</h2>
<p>We link to university and institute websites and other external pages. We are not responsible for their content, availability or privacy practices.</p>

<h2>Liability</h2>
<p>The site is provided as it is. To the extent the law allows, we are not liable for losses arising from reliance on listing information, missed deadlines or decisions made by institutions. Nothing in these terms limits rights you have under consumer law.</p>

<h2>Changes</h2>
<p>We may update these terms and will show the date of the latest version at the top of this page.</p>

<h2>Contact</h2>
<p><a href="mailto:{email}">{email}</a></p>
</div>"""


def contact(site, email, form_action, whatsapp):
    action = f'action="{form_action}" method="post"' if form_action else f'action="mailto:{email}" method="post" enctype="text/plain"'
    wa = f'<li>WhatsApp: <a href="https://wa.me/{whatsapp}">message us</a></li>' if whatsapp else ""
    return f"""<section class="subhero"><div class="wrap"><h1>Contact us</h1><p class="lead">Questions about a listing, a service order, a correction or a takedown request. We usually reply within one working day.</p></div></section>
<div class="wrap">
  <section class="order">
    <div>
      <h2>Ways to reach us</h2>
      <ul>
        <li>Email: <a href="mailto:{email}">{email}</a></li>
        {wa}
      </ul>
      <h3>Institutions</h3>
      <p>If you published a position and want it corrected or removed, send us the listing link. We act within two working days.</p>
      <h3>Applicants</h3>
      <p>We cannot answer questions on behalf of universities. For questions about a specific position, contact the person named in the official announcement.</p>
    </div>
    <form class="order-form" {action}>
      <label>Your name<input name="name" required autocomplete="name"></label>
      <label>Email<input name="email" type="email" required autocomplete="email"></label>
      <label>Subject<select name="subject"><option>Question about a listing</option><option>Service order</option><option>Correction or takedown</option><option>Partnership or advertising</option><option>Other</option></select></label>
      <label>Message<textarea name="message" rows="6" required></textarea></label>
      <button class="btn btn-sun" type="submit">Send message</button>
      <p class="muted small">By sending this form you agree that we use your details to reply to you, as described in our <a href="privacy.html">privacy policy</a>.</p>
    </form>
  </section>
</div>"""


def advertise(site, email, cur, n_positions):
    subject = "Advertising%20on%20" + site
    return f"""<section class="subhero"><div class="wrap"><h1>Advertise with {site}</h1><p class="lead">Reach PhD candidates and postdoctoral researchers from around the world, at the moment they are choosing where to apply. We currently list {n_positions} open positions, with a strong audience from Asia, Africa, the Middle East and Europe.</p></div></section>
<div class="wrap">
  <div class="svc-grid">
    <article class="svc">
      <h2>Featured position</h2>
      <p>Your vacancy pinned to the top of the relevant lists, highlighted, and written up in full by us from your announcement.</p>
      <ul><li>Top of the homepage and PhD, postdoc or China page</li><li>"Featured" highlight</li><li>Included in the weekly newsletter</li></ul>
      <a class="btn btn-teal" href="mailto:{email}?subject=Featured%20position">Feature a position</a>
    </article>
    <article class="svc">
      <h2>Newsletter sponsorship</h2>
      <p>A short message and link at the top of our weekly email of new positions, sent to subscribed researchers.</p>
      <ul><li>One sponsor per issue</li><li>Text and link written with you</li><li>Ideal for programmes, scholarships and summer schools</li></ul>
      <a class="btn btn-teal" href="mailto:{email}?subject=Newsletter%20sponsorship">Sponsor an issue</a>
    </article>
    <article class="svc">
      <h2>Banner placement</h2>
      <p>Your banner on every position page, for graduate programmes, research institutes, language schools or academic services.</p>
      <ul><li>Shown across all listing pages</li><li>Your own image and link</li><li>Monthly visitor report</li></ul>
      <a class="btn btn-teal" href="mailto:{email}?subject=Banner%20advertising">Book a banner</a>
    </article>
  </div>
  <section class="order">
    <div>
      <h2>Universities and research groups</h2>
      <p>Basic listings are always free: we add open PhD and postdoc positions so that researchers can find them. Paid options give your vacancy more visibility. Featured and sponsored content is always clearly labelled.</p>
      <h3>What we do not accept</h3>
      <p>Paid admission or "guaranteed placement" schemes, essay mills, or anything that charges applicants to apply. We protect our readers first.</p>
    </div>
    <div>
      <h2>Get in touch</h2>
      <p>Email <a href="mailto:{email}?subject={subject}">{email}</a> with your organisation, what you want to promote and your preferred dates. We reply within one working day with availability and a quote.</p>
      <p class="muted small">Rates depend on the placement, duration and timing. We tailor packages for universities, doctoral schools and funding programmes.</p>
      <a class="btn btn-sun" href="mailto:{email}?subject={subject}">Email us about advertising</a>
    </div>
  </section>
</div>"""


def author(site, email):
    person = {
        "@context": "https://schema.org", "@type": "Person", "name": "Dr. Sohaib Khan",
        "jobTitle": "Postdoctoral Researcher",
        "affiliation": {"@type": "Organization", "name": "University of Gdańsk"},
        "alumniOf": {"@type": "CollegeOrUniversity", "name": "University of Rome Tor Vergata"},
        "sameAs": ["https://orcid.org/0000-0003-0618-8844"],
    }
    import json as _j
    ld = '<script type="application/ld+json">' + _j.dumps(person, ensure_ascii=False) + "</script>"
    body = f"""<section class="subhero"><div class="wrap"><h1>Dr. Sohaib Khan</h1><p class="lead">Founder of {site}. Postdoctoral researcher in genomics and bioinformatics.</p></div></section>
<div class="wrap prose-page">
<h2>About me</h2>
<p>I am a postdoctoral researcher at the University of Gdańsk, Poland, with a PhD (with honours) from the University of Rome Tor Vergata and 12 peer-reviewed publications, listed on my <a href="https://orcid.org/0000-0003-0618-8844" rel="noopener" target="_blank">ORCID profile</a>. I have studied and worked in Pakistan, China, Italy and Poland, so I know first-hand how confusing international applications can be: scattered university websites, ads in languages you do not read, and unclear rules about who can apply. This site is the tool I wish I had.</p>

<h2>What I do on this site</h2>
<ul>
<li>I write the guides on applying for PhD and postdoc positions, based on my own applications in Europe and China.</li>
<li>I personally deliver the <a href="services.html">CV reviews, cover letters and application packages</a>.</li>
<li>I oversee how listings are collected and written. Listings are summarised with the help of AI tools from the official announcements, checked automatically against the original ad, and always link to the official page, which remains the final word.</li>
</ul>

<h2>Contact</h2>
<p>Questions, corrections or partnership ideas: <a href="mailto:{email}">{email}</a> or the <a href="contact.html">contact form</a>.</p>
</div>"""
    return body, ld


def cookies(site, email):
    return f"""<section class="subhero"><div class="wrap"><h1>Cookie policy</h1><p class="lead">Last updated 11 December 2026</p></div></section>
<div class="wrap prose-page">
<p>This page explains which cookies and similar technologies {site} uses, why, and how you can change your choice at any time. It should be read together with our <a href="privacy.html">privacy policy</a>.</p>

<h2>What cookies are</h2>
<p>Cookies are small text files that a website stores in your browser. Similar technologies, such as your browser's local storage, work in the same way. Some are needed for a site to work; others are used for advertising or measurement and need your consent.</p>

<h2>Your choice</h2>
<p>When you first visit, a banner lets you choose <strong>Reject all</strong>, <strong>Essential only</strong> or <strong>Accept all</strong>. Nothing except essential storage is used until you choose. You can change your choice at any time with the <a href="#" id="cookie-settings-2">Cookie settings</a> link at the bottom of every page.</p>

<h2>What we use</h2>
<div class="tbl"><table>
<thead><tr><th>Name</th><th>Provider</th><th>Purpose</th><th>Type</th><th>Duration</th></tr></thead>
<tbody>
<tr><td>rs-consent</td><td>{site}</td><td>Remembers your cookie choice so the banner does not appear on every page.</td><td>Essential (local storage)</td><td>Until you clear your browser data or change your choice</td></tr>
<tr><td>__cf_bm and similar</td><td>Cloudflare</td><td>Protects the site against bots and abuse. Set only when Cloudflare needs it.</td><td>Essential</td><td>Up to 30 minutes</td></tr>
<tr><td>Google advertising cookies (for example __gads, __gpi, IDE)</td><td>Google</td><td>Show and measure advertisements, and personalise them if you allow it. Only used if you choose Accept all, and only once advertising is active on the site.</td><td>Advertising</td><td>Up to 13 months</td></tr>
</tbody></table></div>
<p>We do not use analytics cookies. If we add privacy-friendly visitor statistics, they will work without cookies and will be listed here.</p>

<h2>Third-party websites</h2>
<p>Each position links to the official page of the university or research institution. Those websites have their own cookie and privacy policies, which we do not control.</p>

<h2>How to control cookies in your browser</h2>
<p>Besides our cookie settings, you can block or delete cookies in your browser settings. Blocking essential storage means the banner will appear again on each visit. Learn more about Google's advertising cookies at <a href="https://policies.google.com/technologies/ads" rel="noopener" target="_blank">policies.google.com/technologies/ads</a>.</p>

<h2>Changes to this policy</h2>
<p>We will update this page when we add or remove a cookie, for example when advertising starts. The date at the top shows the latest version.</p>

<h2>Contact</h2>
<p>Questions about cookies or privacy: <a href="mailto:{email}">{email}</a>.</p>
</div>"""
