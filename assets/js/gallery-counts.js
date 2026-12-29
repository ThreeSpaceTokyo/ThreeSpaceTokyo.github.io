// Coarse totals only. Keep attribution in this tab, with no visitor identifier.
(function () {
  'use strict';
  if (location.hostname !== 'threespacetokyo.com' || navigator.globalPrivacyControl ||
      navigator.doNotTrack === '1' || navigator.webdriver || /bot|crawler|spider|preview/i.test(navigator.userAgent)) return;
  const endpoint = 'https://three-space-metrics.liuxx479.workers.dev/count';
  const key = 'tst-attribution';
  const url = new URL(location.href);
  const query = url.searchParams;
  const ref = document.referrer ? new URL(document.referrer) : null;
  const internal = ref && ref.origin === url.origin;
  const host = ref ? ref.hostname : '';
  const pages = ['about','exhibitions','workshops','mendtokyo','works','floorplan','opencall'];
  function section(path) {
    const slug = path.replace(/^\/ja\//,'/').split('/')[1];
    if (slug==='exhibitions') {
      const detail=path.replace(/^\/ja\//,'/').split('/')[2];
      if (['berlin-sick-sok-out-src','negar-kaghazchi-birthday-stories','yuko-uchida-spirits-in-the-rice-field'].includes(detail)) return detail;
    }
    if (path.startsWith('/mendtokyo/thanks/')) return 'thanks';
    return !slug ? 'home' : pages.includes(slug) ? slug : 'other';
  }
  const page = section(url.pathname);
  const lang = /\/ja\//.test(url.pathname) ? 'ja' : /\/fr\//.test(url.pathname) ? 'fr' : 'en';
  function channel() {
    const tag = (query.get('utm_source')||'').toLowerCase().replace(/[- ]/g,'_');
    const medium = (query.get('utm_medium')||'').toLowerCase();
    if (['google_maps','google_business_profile','gmb','gbp','maps'].includes(tag) ||
        (tag==='google' && ['maps','gbp','google_maps'].includes(medium))) return 'google_maps';
    if (query.has('gclid') || tag==='google' && ['cpc','ppc'].includes(medium)) return 'google_ads';
    if (medium==='email'||tag==='newsletter') return 'email';
    if (medium==='qr') return 'qr';
    if (tag==='ig') return 'instagram';
    if (tag==='fb') return 'facebook';
    if (tag==='twitter') return 'x';
    if (tag) return 'google google_ads instagram facebook threads tiktok youtube x linkedin pinterest bing yahoo duckduckgo chatgpt ai email qr airbnb line whatsapp social search'.split(' ').includes(tag) ? tag : 'other';
    if (!host || internal) return 'direct';
    if (/^maps\.google\.|^maps\.app\.goo\.gl$/.test(host)) return 'google_maps';
    if (/^(mail|outlook)\./.test(host)) return 'email';
    if (/(^|\.)(t\.co|twitter\.com)$/.test(host)) return 'x';
    if (/(^|\.)(perplexity\.ai|claude\.ai|gemini\.google\.com)$/.test(host)) return 'ai';
    if (host==='chat.openai.com') return 'chatgpt';
    const match=host.match(/(?:^|\.)(google|instagram|facebook|threads|tiktok|youtube|x|linkedin|pinterest|bing|yahoo|duckduckgo|chatgpt|airbnb|line|whatsapp)\./);
    return match ? match[1] : 'referral';
  }
  let prev;
  try { prev=JSON.parse(sessionStorage.getItem(key)); } catch (_) {}
  const fresh=!prev || Date.now()-prev.at>1800000 || (!internal && (host || query.has('utm_source') || query.has('gclid')) && page!=='thanks');
  const source=fresh ? channel() : prev.source;
  const workshop=page==='mendtokyo';
  let route=fresh ? 'none' : prev.route;
  if (workshop && (fresh || route==='none')) route=internal ? (section(ref.pathname)==='workshops'?'workshops':'gallery'):'landing';
  function save(next) {
    try { sessionStorage.setItem(key, JSON.stringify({source,route:next,at:Date.now()})); } catch (_) {}
  }
  function count(event) {
    fetch(endpoint,{method:'POST',mode:'no-cors',credentials:'omit',referrerPolicy:'no-referrer',keepalive:true,
      body:[source,route,page,lang,event].join('|')}).catch(()=>{});
  }
  save(route);
  if (fresh) count('visit');
  count('page');
  if (page==='thanks') count('checkout_return');
  function track(e) {
    if(e.type==='auxclick' && e.button!==1) return;
    const a=e.target.closest('a[href]');
    if(!a) return;
    const to=new URL(a.href,url);
    const local=to.origin===url.origin;
    if(local && section(to.pathname)==='mendtokyo' && (!workshop || a.closest('#site-nav'))) {
      const next=a.closest('#site-nav')?'menu':page==='workshops'?'workshops':'gallery';
      save(next);
      count(next==='menu'?'menu':next==='workshops'?'workshop_link':'gallery_link');
    } else if(workshop && local && to.hash==='#sessions') count('calendar');
    else if(workshop && a.matches('#mt-cal .chip, .sessions .book')) {
      count(/(^|\.)(square\.link|squareup\.com|square\.site)$/.test(to.hostname) ||
          to.hostname==='mendtokyo-book.liuxx479.workers.dev'?'square':
          /(^|\.)airbnb\./.test(to.hostname)?'airbnb':to.protocol==='mailto:'?'email':'other_booking');
    } else if(to.protocol==='mailto:') count('email');
    else if(/(^|\.)instagram\.com$/.test(to.hostname)) count('instagram');
    else if(to.hostname==='forms.gle'||to.hostname==='docs.google.com' && to.pathname.startsWith('/forms/')) count('application');
    else if(/^maps\./.test(to.hostname)||to.hostname==='www.google.com' && to.pathname.startsWith('/maps')) count('directions');
    else if(page==='about' && to.hostname==='square.link') count('support');
  }
  document.addEventListener('click',track,true);
  document.addEventListener('auxclick',track,true);
})();
