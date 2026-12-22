"""The starting designs, packed by pack-designs.py from assets/designs. Do not edit this copy."""
INDEX = r'''{"schema": "buildroom-designs/1",
 "note": "Eight whole homepages to start from. Each is a made-up business. Take the structure and the craft; every word, color and picture becomes the member's.",
 "designs": [
  {"id": "long-view", "is": "a slow walk through a place", "for": "homes, property, inns, architects, interiors, gardens, venues, travel", "photos": 4, "needs": "one wide photograph good enough to fill a screen", "feels": "calm, expensive, unhurried", "names": ["Marrow", "Ines", "Walt", "Colette", "River room"]},
  {"id": "sign-painter", "is": "the door of the work truck", "for": "trades, repairs, movers, garages, landscapers, cleaners, anyone people phone in a hurry", "photos": 2, "needs": "one photo of the owner or the tools; works with one", "feels": "loud, honest, local", "names": ["Dunmore", "Pete", "Kowalczyk", "Scranton"]},
  {"id": "paperback", "is": "a paperback, face up on a table", "for": "coaches, writers, teachers, classes, counselors, anyone selling a conversation or an idea", "photos": 0, "needs": "no photos: a drawing made of a few plain shapes", "feels": "bold, literary, a little wry", "names": ["Harriet", "Long Sunday", "Tom"]},
  {"id": "counter", "is": "the shop window and today's list", "for": "food, cafes, bakeries, farm stands, salons, small shops", "photos": 2, "needs": "one close photo of the thing they are known for, on a plain background", "feels": "generous, cheeky, hungry", "names": ["Odile", "Pleasant Street"]},
  {"id": "broadsheet", "is": "the front page of a newspaper", "for": "lawyers, accountants, advisors, consultants, financial and estate work, associations", "photos": 1, "needs": "one real photo, shown in black and white; works with none", "feels": "serious, plain spoken, established", "names": ["Ostrander", "Pike", "Marian", "Ruth", "Superior Street"]},
  {"id": "portrait", "is": "a person standing in front of you", "for": "speakers, authors, performers, personal brands, executive coaches", "photos": 2, "needs": "one strong photo of the person, looking at the camera", "feels": "direct, modern, confident", "names": ["Nora", "Vance"]},
  {"id": "daybook", "is": "the appointment, minute by minute", "for": "clinics, therapists, physios, dentists, bookkeepers, tutors, anyone whose customers are nervous before they come", "photos": 0, "needs": "no photos: one line drawing and a real sequence", "feels": "clear, kind, bright", "names": ["Halden", "Ingrid", "Walter", "Dolores"]},
  {"id": "workbench", "is": "the back step where the work is photographed", "for": "makers, artists, photographers, builders with finished projects, studios", "photos": 5, "needs": "four or more photos of finished work", "feels": "spare, exact, quiet", "names": ["Teller", "Ada", "Marfa"]}
 ]}
'''
PAGES = {
    "long-view": r'''<!doctype html>
<html lang="en" data-eyebrows="off" data-head-italic="off" data-buttons="solid" data-photo="natural" data-hero="full-photo" data-texture="none" data-density="airy" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Marrow Creek House, a four-room inn above the river</title>
<meta name="description" content="Four rooms, one long table and a river you can hear from bed. Marrow Creek House, Oregon.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,300;6..72,400&family=Hanken+Grotesk:wght@400;600&display=swap">
<style>
:root{
  --c-bg:#fbfbf9;--c-surface:#e6eae5;--c-ink:#18211d;--c-muted:#4d5a53;--c-accent:#1f4a3a;--c-accent-ink:#f4f7f2;--c-line:#c5cec7;
  --font-head:"Newsreader",Georgia,serif;--font-body:"Hanken Grotesk",system-ui,sans-serif;--w-head:300;
  --size-base:18px;--scale:1.3;--measure:58ch;--leading:1.6;--space:8px;--radius:0px;--shadow:none;--motion:1;
  --gut:clamp(20px,4.6vw,76px);--col:calc((100vw - 2*var(--gut))/12)}
@media (prefers-reduced-motion:reduce){:root{--motion:0}}
*{box-sizing:border-box}
body{margin:0;background:var(--c-bg);color:var(--c-ink);font:var(--size-base)/var(--leading) var(--font-body);overflow-x:clip}
h1,h2,h3{font-family:var(--font-head);font-weight:var(--w-head);letter-spacing:-.022em;line-height:1.02;margin:0;text-wrap:balance}
p{margin:0;max-width:var(--measure)}img{display:block;width:100%;height:100%;object-fit:cover}
a{color:inherit;text-underline-offset:.22em;text-decoration-thickness:1px}
:focus-visible{outline:3px solid var(--c-accent);outline-offset:4px}
.btn{display:inline-flex;align-items:center;min-height:54px;padding:0 28px;background:var(--c-accent);color:var(--c-accent-ink);text-decoration:none;font-weight:600;border-radius:var(--radius)}
/* the first screen: one photograph, the promise low and large */
.hero{position:relative;min-height:min(100svh,980px);display:flex;flex-direction:column;justify-content:space-between;color:#fff;padding:26px var(--gut) 40px;isolation:isolate}
.hero>.shot{position:absolute;inset:0;z-index:-1}
.hero>.shot:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(8,16,12,.5) 0,rgba(8,16,12,.06) 26%,rgba(8,16,12,.1) 45%,rgba(8,16,12,.78) 100%)}
.top{display:flex;justify-content:space-between;align-items:baseline;gap:24px;font-weight:600}.top b{white-space:nowrap;font:400 clamp(21px,2vw,27px)/1 var(--font-head);letter-spacing:-.01em}.top nav{display:flex;gap:30px}.top a{text-decoration:none;white-space:nowrap}.top a:hover{text-decoration:underline}
.hero h1{font-size:clamp(46px,7.5vw,126px);line-height:.94;font-weight:400;max-width:11em}
.low{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:28px 20px;align-items:end}.low h1{grid-column:1/10}.low div{grid-column:10/13;font-size:17px;line-height:1.5}.low .btn{margin-top:18px;background:#fff;color:#14201a}
/* the statement: set in from the left, so the eye has to travel */
.say{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:20px;padding:clamp(84px,12vw,190px) var(--gut) clamp(70px,9vw,140px)}
.say p:first-child{grid-column:1/4;color:var(--c-muted);padding-top:.6em}.say h2{grid-column:4/13;font-size:clamp(31px,4.15vw,66px);line-height:1.12;max-width:21em}
/* the photo essay: three sizes, nothing lined up by accident */
.essay{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:0 20px;padding:0 0 clamp(80px,11vw,170px)}
.essay figure{margin:0}.essay figcaption{padding:14px 0 0;color:var(--c-muted);font-size:16px;max-width:30em}
.e1{grid-column:1/8}.e1 .shot{aspect-ratio:5/6}.e1 figcaption{padding-left:var(--gut)}
.e2{grid-column:9/13;align-self:end;padding-right:var(--gut)}.e2 .shot{aspect-ratio:3/4}
.e3{grid-column:4/13;margin-top:clamp(64px,9vw,140px)!important}.e3 .shot{aspect-ratio:16/8}
/* what they can have: an index, not boxes */
.rooms{padding:0 var(--gut) clamp(80px,11vw,170px)}.rooms h2{font-size:clamp(38px,5.4vw,86px);margin-bottom:.55em}
.rooms ul{list-style:none;margin:0;padding:0;border-top:1px solid var(--c-ink)}
.rooms li{display:grid;grid-template-columns:minmax(0,4fr) minmax(0,5fr) minmax(0,2fr);gap:20px;align-items:baseline;padding:30px 0 32px;border-bottom:1px solid var(--c-line)}
.rooms h3{font-size:clamp(29px,3.1vw,48px)}.rooms li b{font:400 clamp(22px,1.9vw,30px)/1.2 var(--font-head);text-align:right}
/* one voice, on the brand's color, edge to edge */
.voice{background:var(--c-accent);color:var(--c-accent-ink);padding:clamp(80px,11vw,180px) var(--gut);display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:20px}
.voice blockquote{margin:0;grid-column:1/11;font:300 clamp(34px,5.5vw,92px)/1.04 var(--font-head);letter-spacing:-.025em;text-wrap:pretty}.voice cite{grid-column:1/11;font-style:normal;margin-top:18px}
/* the plain facts */
.facts{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:40px 20px;padding:clamp(80px,10vw,160px) var(--gut)}
.facts h2{grid-column:1/5;font-size:clamp(34px,3.7vw,58px)}.facts dl{grid-column:6/13;margin:0;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2.2fr);gap:0 20px}
.facts dt,.facts dd{margin:0;padding:18px 0;border-top:1px solid var(--c-line)}.facts dt{font-weight:600}
/* the ask, as large as the promise */
.ask{padding:0 var(--gut) 34px}.ask a.big{display:block;font:300 clamp(42px,9.4vw,156px)/.95 var(--font-head);letter-spacing:-.04em;text-decoration-thickness:2px;text-underline-offset:.1em;margin:.14em 0 .35em}
.ask small{display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px 30px;border-top:1px solid var(--c-line);padding-top:20px;font-size:16px;color:var(--c-muted)}
[data-photo="mono"] img{filter:grayscale(1)}[data-photo="warm"] img{filter:sepia(.16) saturate(1.08)}
@media (max-width:760px){
  .top nav a:not(:last-child){display:none}.hero{min-height:92svh;padding-bottom:28px}.low h1,.low div,.say p:first-child,.say h2,.voice blockquote,.voice cite,.facts h2,.facts dl{grid-column:1/-1}
  .e1{grid-column:1/12}.e2{grid-column:5/13;margin-top:44px!important}.e3{grid-column:1/-1}.e3 figcaption{padding-left:var(--gut)}.e3 .shot{aspect-ratio:4/3}
  .rooms li{grid-template-columns:minmax(0,1fr) auto;gap:8px 18px}.rooms li p{grid-column:1/-1;grid-row:2}
  .facts dl{grid-template-columns:minmax(0,1fr)}.facts dt{padding-bottom:0}.facts dd{border:0;padding-top:4px}}
</style>
</head>
<body>
<header class="hero">
  <div class="shot"><img src="img/long-view-hero.jpg" alt="The house at dusk, lit from inside, under a large tree" data-shot="The place itself at dusk with the lights on, from across the lawn. Wide. Leave the lower third dark and quiet for the words."></div>
  <div class="top"><b>Marrow Creek House</b><nav><a href="#rooms">Rooms</a><a href="#facts">Getting here</a><a href="tel:+15415550126">(541) 555-0126</a></nav></div>
  <div class="low"><h1>Four rooms, one long table, and a river you can hear from bed.</h1>
    <div><p>Forty minutes past the last traffic light. Open March to November.</p><a class="btn" href="tel:+15415550126">Call to book a room</a></div></div>
</header>
<main>
<section class="say"><p>Run by Ines and Walt Marrow since 2011</p><h2>We bought a house nobody wanted because of the sound outside it. There is no television, no lobby and no check-in time. There is breakfast when you come down, and dinner at seven if you tell us by noon.</h2></section>
<section class="essay" aria-label="The house">
  <figure class="e1"><div class="shot"><img src="img/long-view-a.jpg" alt="The timber front of the house in morning light" data-shot="The front, straight on, in plain morning light. A person walking through it, small."></div><figcaption>The front was cedar in 1931 and is cedar again. Walt did it over two winters.</figcaption></figure>
  <figure class="e2"><div class="shot"><img src="img/long-view-b.jpg" alt="A sunny sitting room full of plants" data-shot="One corner people really use. Window light, nothing tidied away."></div><figcaption>The reading room. The chair by the window is always taken by nine.</figcaption></figure>
  <figure class="e3"><div class="shot"><img src="img/long-view-c.jpg" alt="The long living room opening to the garden" data-shot="The biggest room, wide, from the doorway a guest first stands in."></div><figcaption>Nobody has ever asked where to put their boots. By the door, with ours.</figcaption></figure>
</section>
<section class="rooms" id="rooms"><h2>The rooms</h2><ul>
  <li><h3>River</h3><p>The big one, over the water. A bath under the window, and the loudest night's sleep in the county.</p><b>$240</b></li>
  <li><h3>Orchard</h3><p>Morning sun, two beds, and the short walk to coffee. Best with a friend.</p><b>$210</b></li>
  <li><h3>Loft</h3><p>Up the ladder stairs. You will hit your head once. Everyone does.</p><b>$180</b></li>
  <li><h3>Workshop</h3><p>Across the yard with its own stove and its own door. Dogs sleep here free.</p><b>$225</b></li></ul></section>
<section class="voice"><blockquote>We came for two nights and rearranged the rest of the week by breakfast.</blockquote><cite>Colette, the River room, last October</cite></section>
<section class="facts" id="facts"><h2>The plain facts</h2><dl>
  <dt>Dinner</dt><dd>$38 a person at the long table. One menu. Tell us what you cannot eat.</dd>
  <dt>Children</dt><dd>Welcome, and there is a creek, so please bring your eyes.</dd>
  <dt>Phones</dt><dd>One bar, by the mailbox. The landline is in the hall.</dd>
  <dt>Cancel</dt><dd>A week ahead costs nothing. After that we keep one night.</dd></dl></section>
</main>
<footer class="ask"><p>Ines answers. If she is in the garden, leave a number and she will call you back by supper.</p><a class="big" href="tel:+15415550126">(541) 555-0126</a><small><span>Marrow Creek House, Oregon</span><span>Four rooms, open March to November</span></small></footer>
</body></html>
''',
    "sign-painter": r'''<!doctype html>
<html lang="en" data-eyebrows="off" data-head-italic="off" data-buttons="solid" data-photo="natural" data-hero="split" data-texture="none" data-density="regular" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dunmore Roofing, Scranton. Slate, tin and flat roofs</title>
<meta name="description" content="Slate, tin and flat roofs fixed in Scranton since 1974. Call Pete.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@700;800;900&family=Public+Sans:wght@400;700&display=swap">
<style>
:root{
  --c-bg:#ffffff;--c-surface:#f2c230;--c-ink:#15171c;--c-muted:#44474f;--c-accent:#b3261e;--c-accent-ink:#ffffff;--c-line:#15171c;
  --font-head:"Big Shoulders Display","Arial Narrow",Impact,sans-serif;--font-body:"Public Sans",system-ui,sans-serif;--w-head:900;
  --size-base:19px;--scale:1.35;--measure:56ch;--leading:1.5;--space:8px;--radius:0px;--shadow:none;--motion:1;--gut:clamp(18px,3.4vw,56px)}
@media (prefers-reduced-motion:reduce){:root{--motion:0}}
*{box-sizing:border-box}body{margin:0;background:var(--c-bg);color:var(--c-ink);font:var(--size-base)/var(--leading) var(--font-body);overflow-x:clip}
h1,h2,h3,.n{font-family:var(--font-head);font-weight:var(--w-head);line-height:.84;letter-spacing:-.012em;margin:0;text-transform:uppercase}
p{margin:0;max-width:var(--measure)}img{display:block;width:100%;height:100%;object-fit:cover}a{color:inherit}:focus-visible{outline:4px solid var(--c-accent);outline-offset:3px}
/* the truck door: the name and the number are the design */
.door{background:var(--c-surface);padding:22px var(--gut) 0;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:0 20px}
.door .bar{grid-column:1/-1;display:flex;justify-content:space-between;gap:20px;font-weight:700;padding-bottom:18px;border-bottom:4px solid var(--c-ink)}
.door h1{grid-column:1/-1;font-size:27.2vw;line-height:.76; /* size the name so it fills the width: about 190 divided by its number of letters, in vw */ padding:.12em 0 .1em;margin-left:-.035em;white-space:nowrap}
.door .what{grid-column:1/6;padding:26px 0 40px;font-size:clamp(20px,1.7vw,25px);line-height:1.4;font-weight:700}
.door .pic{grid-column:6/13;margin:0 calc(-1*var(--gut)) -110px 0;aspect-ratio:16/8.4;position:relative;z-index:1}
/* the number, bigger than anything else, is the button */
.call{background:var(--c-ink);color:#fff;padding:54px var(--gut) 58px;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:18px 20px;align-items:end}
.call p{grid-column:1/6;padding-top:0}.call a{grid-column:1/-1;font:900 clamp(62px,14.6vw,246px)/.8 var(--font-head);text-decoration:none;letter-spacing:-.02em;white-space:nowrap;padding-top:.12em}.call a:hover{color:var(--c-surface)}
/* the price board: set like a board, read like a promise */
.board{padding:clamp(70px,8vw,130px) var(--gut)}.board h2{font-size:clamp(54px,8.6vw,146px);max-width:9em;margin-bottom:.42em}
.board ol{list-style:none;margin:0;padding:0;border-top:6px solid var(--c-ink)}
.board li{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,4.4fr) minmax(0,2fr);gap:12px 30px;align-items:center;padding:20px 0 22px;border-bottom:2px solid var(--c-line)}
.board h3{font-size:clamp(34px,4.3vw,72px)}.board .n{font-size:clamp(34px,4.3vw,72px);color:var(--c-accent);text-align:right}
/* what sets them apart: one photo, one paragraph, nothing else */
.us{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:0 20px;background:var(--c-surface)}
.us figure{margin:0;grid-column:1/7;min-height:640px}.us div{grid-column:7/13;padding:clamp(48px,6vw,96px) var(--gut) clamp(48px,6vw,96px) clamp(10px,2vw,40px);align-self:end}
.us h2{font-size:clamp(50px,6.5vw,110px);margin-bottom:.34em}.us p+p{margin-top:1em}
/* a customer, in the size they deserve */
.word{padding:clamp(80px,10vw,160px) var(--gut)}.word blockquote{margin:0;font:800 clamp(42px,7.4vw,126px)/.9 var(--font-head);text-transform:uppercase;letter-spacing:-.012em;max-width:12.5em;text-wrap:balance}.word cite{display:block;font-style:normal;font-weight:700;margin-top:28px}
.foot{background:var(--c-accent);color:var(--c-accent-ink);padding:40px var(--gut) 44px;display:flex;flex-wrap:wrap;gap:12px 60px;font-weight:700}.foot a{font-weight:700}
[data-photo="mono"] img{filter:grayscale(1) contrast(1.05)}
@media (max-width:760px){.door .bar span:nth-child(2){display:none}.door h1{font-size:26.6vw}.door .what{grid-column:1/-1;padding:22px 0 26px}.door .pic{grid-column:1/-1;margin:0 calc(-1*var(--gut));aspect-ratio:4/3}
 .call p,.us figure,.us div{grid-column:1/-1}.call{padding:40px var(--gut) 44px}.board li{grid-template-columns:minmax(0,1fr) auto}.board li p{grid-column:1/-1;grid-row:2}.us figure{min-height:0;aspect-ratio:1}.us div{padding:40px var(--gut) 56px}}
</style>
</head>
<body>
<header class="door">
  <div class="bar"><span>Scranton, Pennsylvania</span><span>Slate, tin and flat roofs</span><span>Since 1974</span></div>
  <h1>Dunmore</h1>
  <p class="what">We fix the roof you have. If it needs a new one, Pete shows you the photo, not a brochure.</p>
  <div class="pic"><img src="img/sign-painter-hero.jpg" alt="Pete Dunmore working at the bench" data-shot="The owner at work, close, hands in the frame, not looking at the camera."></div>
</header>
<main>
<section class="call"><p>Pete picks up. If he is on a ladder, he calls back by lunch.</p><a href="tel:+15705550191">570 555-0191</a></section>
<section class="board"><h2>What it costs, before we climb up</h2><ol>
  <li><h3>Find the leak</h3><p>An hour on the roof with a hose. Comes off the bill if we do the repair.</p><span class="n">$95</span></li>
  <li><h3>Slate, by the piece</h3><p>Matched to your roof from our own yard. Up to ten in a morning.</p><span class="n">$62</span></li>
  <li><h3>Tin seam repair</h3><p>Soldered, not smeared with tar. It should outlast the gutter.</p><span class="n">$280</span></li>
  <li><h3>A whole new roof</h3><p>Measured by hand and priced on one page. Good for sixty days.</p><span class="n">Ask</span></li></ol></section>
<section class="us"><figure><img src="img/sign-painter-a.jpg" alt="Tools laid out on a job" data-shot="The tools, the material or the truck. Close, hard light, real wear on it."></figure>
  <div><h2>Three of us. All on the roof.</h2><p>There is no salesman. The man who looks at your roof is the man who fixes it, and his name is on the truck.</p><p>We turn down about one job in five. Usually because you do not need us yet.</p></div></section>
<section class="word"><blockquote>He told me to spend forty dollars. The other fellow said eleven thousand.</blockquote><cite>Mrs. Kowalczyk, Green Ridge Street</cite></section>
</main>
<footer class="foot"><span>Dunmore Roofing</span><span>PA license 048812</span><a href="tel:+15705550191">Call 570 555-0191</a></footer>
</body></html>
''',
    "paperback": r'''<!doctype html>
<html lang="en" data-eyebrows="off" data-head-italic="off" data-buttons="solid" data-photo="natural" data-hero="stacked" data-texture="none" data-density="regular" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Long Sunday, a class for people who cannot sleep</title>
<meta name="description" content="Six Sunday evenings on the telephone with Harriet Bell, for people who lie awake.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Jost:wght@400;500;600&family=Literata:opsz,wght@7..72,400;7..72,600&display=swap">
<style>
:root{
  --c-bg:#ffffff;--c-surface:#e9572b;--c-ink:#141414;--c-muted:#4b4b4b;--c-accent:#141414;--c-accent-ink:#ffffff;--c-line:#141414;
  --font-head:"Jost","Futura","Century Gothic",sans-serif;--font-body:"Literata",Georgia,serif;--w-head:500;
  --size-base:20px;--scale:1.3;--measure:34em;--leading:1.6;--space:8px;--radius:0px;--shadow:none;--motion:1;--gut:clamp(20px,5vw,84px)}
@media (prefers-reduced-motion:reduce){:root{--motion:0}}
*{box-sizing:border-box}body{margin:0;background:var(--c-bg);color:var(--c-ink);font:var(--size-base)/var(--leading) var(--font-body);overflow-x:clip}
h1,h2,h3,.t{font-family:var(--font-head);font-weight:var(--w-head);letter-spacing:-.02em;line-height:1.02;margin:0;text-wrap:balance}p{margin:0;max-width:var(--measure)}p+p{margin-top:1.05em}a{color:inherit;text-underline-offset:.2em}
:focus-visible{outline:4px solid currentColor;outline-offset:4px}.btn{display:inline-flex;align-items:center;min-height:58px;padding:0 30px;background:var(--c-accent);color:var(--c-accent-ink);text-decoration:none;font:600 20px/1 var(--font-head);border-radius:var(--radius)}
/* the cover: a paperback, open on the screen. The drawing is the subject, made of plain shapes */
.cover{min-height:min(100svh,960px);display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);background:var(--c-surface);color:var(--c-ink)}
.cover .art{position:relative;overflow:hidden;background:var(--c-ink);min-height:420px}.cover svg{position:absolute;inset:0;width:100%;height:100%}
.cover .w{display:flex;flex-direction:column;justify-content:space-between;padding:34px var(--gut) 44px;gap:60px}.cover .by{display:flex;justify-content:space-between;gap:20px;font:500 20px/1.3 var(--font-head)}
.cover h1{font-size:clamp(58px,8.1vw,138px);line-height:.9;letter-spacing:-.038em}.cover .sub{font-size:clamp(21px,1.7vw,27px);line-height:1.42;margin-top:30px;max-width:24em}.cover .btn{margin-top:32px}
/* the first page of the book */
.open{padding:clamp(80px,11vw,180px) var(--gut);display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:20px}.open div{grid-column:5/12;font-size:clamp(23px,2vw,31px);line-height:1.52}.open div p:first-child:first-letter{font:500 5.15em/.74 var(--font-head);float:left;padding:.07em .1em 0 0;color:var(--c-surface)}.open h2{grid-column:1/5;font-size:clamp(28px,2.5vw,40px)}
/* the contents page: what happens, in order, because it is an order */
.contents{border-top:3px solid var(--c-line);margin:0 var(--gut);padding:clamp(50px,6vw,96px) 0 clamp(80px,10vw,160px)}.contents h2{font-size:clamp(46px,6.2vw,104px);margin-bottom:.6em}
.contents ol{list-style:none;margin:0;padding:0}.contents li{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:baseline;gap:4px 18px;padding:15px 0}.contents li b{font:500 clamp(26px,2.9vw,46px)/1.14 var(--font-head);letter-spacing:-.02em;display:flex;align-items:baseline;gap:14px}.contents li b:after{content:"";flex:1;border-bottom:3px dotted currentColor;transform:translateY(-.16em);min-width:30px}.contents li i{font:500 clamp(22px,2vw,32px)/1 var(--font-head)}.contents li p{grid-column:1/-1;color:var(--c-muted)}
/* the back cover: praise, price, and how to get it */
.back{background:var(--c-ink);color:#fff;padding:clamp(70px,9vw,150px) var(--gut);display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:60px 20px}
.back blockquote{margin:0;grid-column:1/8;font:500 clamp(36px,4.9vw,84px)/1.03 var(--font-head);letter-spacing:-.03em;text-wrap:balance}.back cite{display:block;font:400 19px/1.5 var(--font-body);letter-spacing:0;margin-top:26px}
.back .slip{grid-column:9/13;background:var(--c-surface);color:var(--c-ink);padding:30px 30px 34px;align-self:end}.slip .t{font-size:clamp(60px,6vw,96px)}.slip a{display:block;font:600 clamp(26px,2.2vw,34px)/1.2 var(--font-head);margin-top:22px}
.end{padding:26px var(--gut) 30px;display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px 40px;font-size:17px}
@media (max-width:760px){.cover{grid-template-columns:minmax(0,1fr);min-height:0}.cover .w{order:1;padding:24px var(--gut) 40px;gap:44px}.cover .art{order:2;min-height:78vw}.open h2,.open div,.back blockquote,.back .slip{grid-column:1/-1}.contents li b:after{display:none}.contents li b{display:block}}
</style>
</head>
<body>
<header class="cover">
  <div class="w"><div class="by"><span>Harriet Bell</span><a href="tel:+16175550133">(617) 555-0133</a></div>
    <div><h1>The Long Sunday</h1><p class="sub">Six Sunday evenings on the telephone, for people who lie awake doing arithmetic about tomorrow.</p><a class="btn" href="tel:+16175550133">Call Harriet</a></div></div>
  <div class="art"><svg viewBox="0 0 700 900" preserveAspectRatio="xMidYMid slice" role="img" aria-label="A lit window and a moon over a dark row of houses">
    <rect width="700" height="900" fill="#141414"/><circle cx="470" cy="250" r="150" fill="#fff"/><circle cx="420" cy="215" r="150" fill="#141414"/>
    <path d="M0 640 140 540 280 640V900H0Z" fill="#e9572b"/><path d="M280 700 450 575 620 700V900H280Z" fill="#fff"/><path d="M620 660 700 600V900H620Z" fill="#e9572b"/>
    <rect x="405" y="720" width="90" height="110" fill="#e9572b"/><path d="M450 720v110M405 775h90" stroke="#fff" stroke-width="7"/><rect x="90" y="690" width="60" height="74" fill="#141414"/></svg></div>
</header>
<main>
<section class="open"><h2>From Harriet</h2><div><p>I was a night nurse for twenty-six years. I know what people say at four in the morning, and I know that almost none of it is true by breakfast.</p><p>This is not a sleep program. I will not ask about your phone or your mattress. We talk, on six Sundays, about the thing you keep counting.</p></div></section>
<section class="contents"><h2>Six Sundays, at seven</h2><ol>
  <li><b>The four o'clock list</b><i>Feb 7</i><p>You read it to me. We cross out what belongs to somebody else.</p></li>
  <li><b>Whose voice is that?</b><i>Feb 14</i><p>It is rarely yours.</p></li>
  <li><b>The worst that happened</b><i>Feb 21</i><p>As opposed to the worst that might.</p></li>
  <li><b>What the body is for</b><i>Feb 28</i><p>A short one. You will be told to go for a walk.</p></li>
  <li><b>One true sentence</b><i>Mar 7</i><p>To keep by the bed.</p></li>
  <li><b>Monday</b><i>Mar 14</i><p>We plan an ordinary one.</p></li></ol></section>
<section class="back"><blockquote>I still wake up. I just do not get out the calculator.<cite>Tom, who said I could tell you</cite></blockquote>
  <div class="slip"><p class="t">$420</p><p>All six evenings. Eight people at a time, never more. The next Sundays start February 7.</p><a href="tel:+16175550133">(617) 555-0133</a></div></section>
</main>
<footer class="end"><span>The Long Sunday</span><span>Harriet is not a doctor and this is not treatment. If nights feel dangerous, call 988.</span></footer>
</body></html>
''',
    "counter": r'''<!doctype html>
<html lang="en" data-eyebrows="off" data-head-italic="off" data-buttons="solid" data-photo="natural" data-hero="stacked" data-texture="none" data-density="regular" data-theme="light">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Odile's Bread, Portland, Maine</title><meta name="description" content="Bread from six in the morning until it is gone. Odile's, Portland, Maine.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Abril+Fatface&family=Figtree:wght@400;600;700&display=swap">
<style>
:root{--c-bg:#f7c6cf;--c-surface:#ffffff;--c-ink:#1b2350;--c-muted:#343c68;--c-accent:#1b2350;--c-accent-ink:#ffffff;--c-line:#1b2350;
--font-head:"Abril Fatface","Didot","Bodoni 72",serif;--font-body:"Figtree",system-ui,sans-serif;--w-head:400;--size-base:19px;--scale:1.35;--measure:40em;--leading:1.5;--space:8px;--radius:0px;--shadow:none;--motion:1;--gut:clamp(18px,4vw,66px)}
@media (prefers-reduced-motion:reduce){:root{--motion:0}}*{box-sizing:border-box} body{margin:0;background:var(--c-bg);color:var(--c-ink);font:var(--size-base)/var(--leading) var(--font-body);overflow-x:clip}
h1,h2,h3{font-family:var(--font-head);font-weight:var(--w-head);line-height:.92;letter-spacing:-.015em;margin:0}p{margin:0;max-width:var(--measure)}img{display:block;width:100%;height:100%;object-fit:cover}a{color:inherit;text-underline-offset:.2em}:focus-visible{outline:4px solid var(--c-ink);outline-offset:4px}
/* the window: the thing itself, cut out as a plate, over a name too big to miss */
.win{position:relative;padding:24px var(--gut) 0;min-height:min(100svh,1000px);display:grid;grid-template-rows:auto 1fr auto;overflow:hidden}
.win .bar{display:flex;justify-content:space-between;gap:20px;font-weight:700}.win h1{font-size:clamp(96px,29.5vw,470px);line-height:.72;letter-spacing:-.045em;align-self:start;padding-top:.2em;margin-left:-.03em;white-space:nowrap}
.win .plate{position:absolute;width:min(39vw,560px);aspect-ratio:1;border-radius:50%;overflow:hidden;right:calc(var(--gut) + 1vw);bottom:-7vw;border:clamp(10px,1.4vw,22px) solid #fff;transform:rotate(calc(-7deg*var(--motion)))}
.win .hi{max-width:23em;font-size:clamp(21px,1.75vw,27px);line-height:1.38;font-weight:600;padding-bottom:46px}
/* today: a real menu, set in columns, prices on the line */
.menu{background:var(--c-surface);padding:clamp(80px,9vw,150px) var(--gut) clamp(70px,8vw,130px)}.menu>div{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:end;gap:20px 60px;margin-bottom:clamp(36px,4vw,66px)}.menu h2{font-size:clamp(60px,9.2vw,156px)}
.menu ul{list-style:none;margin:0;padding:0;columns:2;column-gap:clamp(40px,6vw,110px)}.menu li{break-inside:avoid;padding:0 0 26px;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 16px}.menu li b{font:400 clamp(26px,2.5vw,40px)/1.15 var(--font-head)}.menu li i{font:400 clamp(26px,2.5vw,40px)/1.15 var(--font-head)}.menu li p{grid-column:1/-1;color:var(--c-muted)}.menu li.gone b,.menu li.gone i{text-decoration:line-through;text-decoration-thickness:3px;opacity:.55}
/* the room, edge to edge, and one line set into it */
.room{position:relative;height:min(86vh,860px)}.room p{position:absolute;left:0;bottom:0;background:var(--c-bg);padding:30px 40px 30px var(--gut);font:400 clamp(28px,3.4vw,56px)/1.08 var(--font-head);max-width:15em}
/* hours as big as a door sign: most people came for this */
.hours{padding:clamp(80px,9vw,150px) var(--gut);display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:50px 20px}.hours table{grid-column:1/8;border-collapse:collapse;width:100%;font:400 clamp(30px,3.8vw,62px)/1.1 var(--font-head)}.hours td{padding:.2em 0;border-bottom:2px solid var(--c-line)}.hours td+td{text-align:right}.hours div{grid-column:9/13;align-self:end}.hours div p+p{margin-top:1em}.hours a{font-weight:700}
.end{padding:0 var(--gut) 34px;display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px 40px;font-weight:600;font-size:17px}
@media (max-width:760px){.win{min-height:88svh}.win .bar span:last-child{display:none}.win h1{font-size:31vw;align-self:start;padding-top:44px}.win .plate{width:78vw;right:-14vw;bottom:14vh}.win .hi{padding-bottom:30px;background:var(--c-bg);position:relative;padding-top:16px;margin:0 calc(-1*var(--gut));padding-inline:var(--gut);max-width:none}.menu ul{columns:1}.hours table,.hours div{grid-column:1/-1}}
</style></head><body>
<header class="win"><div class="bar"><span>41 Pleasant Street, Portland, Maine</span><span>Open at six</span></div><h1>Odile's</h1><div class="plate"><img src="img/counter-hero.jpg" alt="A sliced dark loaf" data-shot="The one thing you are known for, close, on a plain light background, filling the frame."></div><p class="hi">Bread from six in the morning until it is gone. On Saturdays it is gone by ten.</p></header>
<main><section class="menu"><div><h2>Today</h2><p>We bake what we feel like eating. The list changes when the flour does.</p></div><ul>
<li><b>Country loaf</b><i>9</i><p>Two days old before it meets the oven. Ask for a dark one.</p></li><li><b>Seeded rye</b><i>10</i><p>Dense. Good on Thursday, better on Saturday.</p></li><li><b>Baguette</b><i>4</i><p>At six, at nine and at noon. Eat it on the way home.</p></li><li class="gone"><b>Croissant</b><i>5</i><p>Gone. Sorry. Tomorrow.</p></li><li><b>Cardamom bun</b><i>5</i><p>Knotted, sticky, and not for sharing.</p></li><li><b>Yesterday's bread</b><i>3</i><p>For soup, for toast, for the birds.</p></li></ul></section>
<section class="room"><img src="img/counter-a.jpg" alt="The counter piled with loaves" data-shot="The counter or the room at its busiest. Warm light. Wide enough to crop."><p>Nine stools, no laptops, and butter from up the road.</p></section>
<section class="hours"><table><tr><td>Tuesday to Friday</td><td>6 to 2</td></tr><tr><td>Saturday</td><td>6 to 12</td></tr><tr><td>Sunday, Monday</td><td>Asleep</td></tr></table><div><p>Ring before nine the day before and we will keep a loaf with your name on it.</p><p><a href="tel:+12075550117">(207) 555-0117</a></p></div></section></main>
<footer class="end"><span>Odile's Bread</span><span>Everything here has wheat in it. Nearly everything has butter.</span></footer></body></html>
''',
    "broadsheet": r'''<!doctype html>
<html lang="en" data-eyebrows="off" data-head-italic="off" data-buttons="solid" data-photo="mono" data-hero="stacked" data-texture="none" data-density="compact" data-theme="light">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ostrander and Pike, estate lawyers in Duluth</title><meta name="description" content="Wills, trusts and the awkward conversations. Ostrander and Pike, Duluth, Minnesota.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Libre+Caslon+Condensed:wght@400;600&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&display=swap">
<style>
:root{--c-bg:#ffffff;--c-surface:#eceeea;--c-ink:#101210;--c-muted:#474c48;--c-accent:#8c1c2b;--c-accent-ink:#ffffff;--c-line:#101210;
--font-head:"Libre Caslon Condensed","Times New Roman",serif;--font-body:"Source Serif 4",Georgia,serif;--w-head:400;--size-base:19px;--scale:1.28;--measure:38em;--leading:1.55;--space:8px;--radius:0px;--shadow:none;--motion:1;--gut:clamp(18px,3.6vw,58px)}
@media (prefers-reduced-motion:reduce){:root{--motion:0}}*{box-sizing:border-box} body{margin:0;background:var(--c-bg);color:var(--c-ink);font:var(--size-base)/var(--leading) var(--font-body);overflow-x:clip}h1,h2,h3{font-family:var(--font-head);font-weight:var(--w-head);line-height:1;letter-spacing:-.012em;margin:0;text-wrap:balance}p{margin:0;max-width:var(--measure)}p+p{text-indent:1.4em}a{color:inherit;text-underline-offset:.2em}img{display:block;width:100%;height:100%;object-fit:cover}:focus-visible{outline:3px solid var(--c-accent);outline-offset:4px}
.sheet{padding:0 var(--gut)}
/* the masthead */
.mast{padding:20px 0 0}.mast .bar{display:flex;justify-content:space-between;gap:20px;font-size:17px;padding-bottom:12px}.mast p.name{ /* size the name so it fills the width */ font:400 15vw/.86 var(--font-head);letter-spacing:-.035em;max-width:none;white-space:nowrap;padding:.05em 0 .1em;border-top:1px solid var(--c-line)}
/* the front page: a lead story, a side column, one picture. Rules, not boxes */
.front{border-top:6px solid var(--c-line);display:grid;grid-template-columns:minmax(0,7fr) minmax(0,3fr);gap:0 28px}.lead{padding:24px 0 44px}.lead h1{font-size:clamp(46px,6.5vw,110px);line-height:.95;letter-spacing:-.028em;max-width:10.5em}.lead .cols{columns:2;column-gap:28px;margin-top:30px}.lead .cols p{max-width:none}
.side{border-left:1px solid var(--c-line);padding:24px 0 44px 28px;display:flex;flex-direction:column;justify-content:space-between;gap:34px}.side h2{font-size:clamp(28px,2.5vw,40px);margin-bottom:.35em}.call{display:block;background:var(--c-accent);color:var(--c-accent-ink);text-decoration:none;padding:22px 24px 26px}.call b{display:block;font:400 clamp(32px,3vw,48px)/1.05 var(--font-head);margin-top:4px;white-space:nowrap}
.pic{margin:0;border-top:1px solid var(--c-line);padding:20px 0 0}.pic div{aspect-ratio:21/8.5}.pic figcaption{font-size:16px;padding:10px 0 0;color:var(--c-muted)}[data-photo="mono"] .pic img{filter:grayscale(1) contrast(1.08)}
/* inside pages: four short stories in real columns */
.in{border-top:6px solid var(--c-line);margin-top:clamp(60px,7vw,110px);display:grid;grid-template-columns:repeat(4,minmax(0,1fr))}.in article{padding:22px 26px 46px}.in article:first-child{padding-left:0;grid-column:span 2}.in article+article{border-left:1px solid var(--c-line)}.in h3{font-size:clamp(28px,2.35vw,38px);margin-bottom:.45em}.in article:first-child h3{font-size:clamp(40px,4.7vw,78px)}.in .fee{display:block;font:400 clamp(34px,3vw,50px)/1 var(--font-head);color:var(--c-accent);margin-top:22px}
/* letters */
.letter{border-top:1px solid var(--c-line);padding:clamp(56px,7vw,110px) 0;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:20px}.letter blockquote{margin:0;grid-column:3/12;font:400 clamp(36px,4.9vw,84px)/1.02 var(--font-head);letter-spacing:-.022em;text-wrap:balance}.letter cite{grid-column:3/12;font-style:normal}
.end{border-top:6px solid var(--c-line);padding:18px 0 34px;display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px 40px;font-size:17px}
@media (max-width:820px){.mast .bar span:nth-child(2){display:none}.front,.in{grid-template-columns:minmax(0,1fr)}.lead .cols{columns:1}.side{border-left:0;border-top:1px solid var(--c-line);padding-left:0}.pic div{aspect-ratio:4/3}.in article,.in article:first-child{grid-column:auto;padding:22px 0 34px}.in article+article{border-left:0;border-top:1px solid var(--c-line)}.letter blockquote,.letter cite{grid-column:1/-1}}
</style></head><body><div class="sheet">
<header class="mast"><div class="bar"><span>Duluth, Minnesota</span><span>Wills, trusts and the awkward conversations</span><span>Since 1988</span></div><p class="name">Ostrander &amp; Pike</p></header>
<main><section class="front"><div class="lead"><h1>Your children will not fight over the money. They will fight over the boat.</h1><div class="cols"><p>We have written about four thousand wills in this town, and we have sat in the room afterward more often than we would like. The money is arithmetic. It is the boat, the cabin and the good knives that end up in front of a judge.</p><p>So we ask about the boat first. The first meeting takes an hour and a half, and most of it is a conversation about people. You go home with one page, in plain English, that says who gets what and who decides.</p></div></div>
<aside class="side"><div><h2>Bring this, and nothing else</h2><p>A list of what you own, on any piece of paper. The name of someone you trust. Your reading glasses.</p></div><a class="call" href="tel:+12185550162">Marian answers<b>218 555-0162</b></a></aside></section>
<figure class="pic"><div><img src="img/broadsheet-hero.jpg" alt="Two people talking at a table" data-shot="The two of you with a client at the real table, talking, nobody looking at the camera. It will be black and white."></div><figcaption>The table on Superior Street. It has been cried on, and danced on once.</figcaption></figure>
<section class="in"><article><h3>A will, for people who keep putting it off</h3><p>Two meetings and one signature. If you have a house, a few accounts and nobody you would like to leave out, this is you.</p><span class="fee">$900 for one, $1,300 for a couple</span></article><article><h3>A trust, if you need one</h3><p>Fewer people do than have been sold one. We will tell you which you are, free, on the telephone.</p><span class="fee">$3,400</span></article><article><h3>When somebody has died</h3><p>Call us before you call the bank. The first hour costs nothing, and you can bring your sister.</p><span class="fee">$290 an hour</span></article></section>
<section class="letter"><blockquote>He asked who would want the canoe. My husband and I looked at each other and realized we had never once discussed it.</blockquote><cite>Ruth, Lakeside, who has since discussed it</cite></section></main>
<footer class="end"><span>Ostrander and Pike, 214 West Superior Street</span><span>This page is not legal advice. The hour and a half is.</span></footer></div></body></html>
''',
    "portrait": r'''<!doctype html>
<html lang="en" data-eyebrows="off" data-head-italic="off" data-buttons="solid" data-photo="natural" data-hero="full-photo" data-texture="none" data-density="airy" data-theme="light">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nora Vance. Talks about quitting well</title><meta name="description" content="Nora Vance speaks to companies about how people leave.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Rethink+Sans:wght@400;600;800&display=swap">
<style>
:root{--c-bg:#d9e4ea;--c-surface:#ffffff;--c-ink:#10202b;--c-muted:#3a4d5a;--c-accent:#b5371c;--c-accent-ink:#ffffff;--c-line:#10202b;
--font-head:"Rethink Sans","Helvetica Neue",Arial,sans-serif;--font-body:"Rethink Sans","Helvetica Neue",Arial,sans-serif;--w-head:800;--size-base:19px;--scale:1.35;--measure:36em;--leading:1.5;--space:8px;--radius:0px;--shadow:none;--motion:1;--gut:clamp(18px,3.4vw,56px)}
@media (prefers-reduced-motion:reduce){:root{--motion:0}}*{box-sizing:border-box} body{margin:0;background:var(--c-bg);color:var(--c-ink);font:var(--size-base)/var(--leading) var(--font-body);overflow-x:clip}h1,h2,h3{font-family:var(--font-head);font-weight:var(--w-head);line-height:.94;letter-spacing:-.045em;margin:0;text-wrap:balance}p{margin:0;max-width:var(--measure)}p+p{margin-top:1em}a{color:inherit;text-underline-offset:.2em}img{display:block;width:100%;height:100%;object-fit:cover}:focus-visible{outline:4px solid var(--c-accent);outline-offset:4px}.btn{display:inline-flex;align-items:center;min-height:60px;padding:0 30px;background:var(--c-accent);color:var(--c-accent-ink);text-decoration:none;font-weight:600;font-size:20px;border-radius:var(--radius)}
/* the person, life size, with the name running across them. Page color comes from the photo's own background */
.me{position:relative;min-height:min(100svh,1000px);display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:0 20px;padding:0 var(--gut)}
.me .pic{grid-column:6/13;margin-right:calc(-1*var(--gut));height:min(100svh,1000px)}.me .pic img{object-position:50% 20%}
.me h1{position:absolute;left:var(--gut);bottom:calc(6vw + 30px);font-size:clamp(76px,17.6vw,292px);line-height:.76;letter-spacing:-.068em;color:#fff;mix-blend-mode:normal;margin-left:-.05em}.me h1 span{display:block}.me h1 span:first-child{color:var(--c-ink)}
.me .line{position:absolute;left:var(--gut);top:30px;font-size:clamp(22px,2vw,31px);line-height:1.3;font-weight:600;max-width:15em}.me .btn{position:absolute;left:var(--gut);bottom:30px}
/* the talks: titles do the selling, at full size */
.talks{background:var(--c-surface);padding:clamp(70px,8vw,130px) var(--gut)}.talks ol{list-style:none;margin:0;padding:0}.talks li{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:14px 20px;padding:clamp(30px,3.6vw,58px) 0;border-bottom:3px solid var(--c-line)}.talks li:first-child{padding-top:0}.talks h2{grid-column:1/9;font-size:clamp(44px,6.7vw,112px)}.talks p{grid-column:9/13;align-self:end}
/* in the room */
.room{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);background:var(--c-ink);color:#fff}.room .pic{min-height:min(80vh,760px)}.room blockquote{margin:0;padding:clamp(36px,4vw,66px);align-self:end;font-size:clamp(30px,3.1vw,52px);line-height:1.08;letter-spacing:-.035em;font-weight:600}.room cite{display:block;font:400 18px/1.5 var(--font-body);letter-spacing:0;margin-top:24px}
.book{padding:clamp(80px,9vw,150px) var(--gut) 40px;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:36px 20px}.book h2{grid-column:1/8;font-size:clamp(50px,7.6vw,128px)}.book div{grid-column:8/13;align-self:end}.book a.m{font-weight:600;font-size:clamp(22px,1.9vw,30px)}.book small{grid-column:1/-1;border-top:1px solid var(--c-line);padding-top:18px;margin-top:40px;font-size:16px}
@media (max-width:760px){.me{display:flex;flex-direction:column;min-height:0}.me .pic{order:1;margin:0 calc(-1*var(--gut));height:116vw}.me h1{order:2;position:relative;left:0;bottom:0;font-size:30vw;margin-top:-24vw}.me h1 span:first-child{color:#fff}.me h1 span:last-child{color:var(--c-ink)}.me .line{order:3;position:static;padding:22px 0 0}.me .btn{order:4;position:static;align-self:start;margin:24px 0 44px}.talks h2,.talks p,.book h2,.book div{grid-column:1/-1}.room{grid-template-columns:minmax(0,1fr)}.room .pic{min-height:70vw}}
</style></head><body>
<header class="me"><div class="pic"><img src="img/portrait-hero.jpg" alt="Nora Vance" data-shot="You, from the ribs up, outdoors or against one plain color. Looking straight at the lens. Leave space on the left. The page color is taken from what is behind you."></div><p class="line">I tell rooms full of managers why people really leave, and what the good ones say on the way out.</p><h1><span>Nora</span><span>Vance</span></h1><a class="btn" href="mailto:nora@noravance.example">Ask about a date</a></header>
<main><section class="talks"><ol><li><h2>The exit interview is a lie</h2><p>Forty minutes. What 212 people told me a year after they left, and what they had written on the form.</p></li><li><h2>How to lose somebody well</h2><p>An hour, with a partner exercise nobody enjoys and everybody mentions afterward.</p></li><li><h2>Stay for what?</h2><p>For leadership teams, twelve people at most, half a day. No slides.</p></li></ol></section>
<section class="room"><div class="pic"><img src="img/portrait-a.jpg" alt="A speaker on a stage in front of a full room" data-shot="You at work, from the back of the room, with the audience in it."></div><blockquote>Three of my directors changed something by the Monday. One of them was me.<cite>Head of people, a hospital group in Ohio</cite></blockquote></section>
<section class="book"><h2>Eighteen dates a year. Four left.</h2><div><p>Tell me the date, the city and what went wrong. I answer within two days, and I say no when I am the wrong person.</p><p><a class="m" href="mailto:nora@noravance.example">nora@noravance.example</a></p></div><small>Nora Vance ran hiring at three companies for nineteen years. She has quit twice.</small></section></main></body></html>
''',
    "daybook": r'''<!doctype html>
<html lang="en" data-eyebrows="off" data-head-italic="off" data-buttons="solid" data-photo="natural" data-hero="stacked" data-texture="none" data-density="regular" data-theme="light">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Halden Physio, Tacoma. What happens on your first visit</title><meta name="description" content="Physiotherapy for knees, hips and backs in Tacoma. See the whole first visit before you book.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Besley:wght@500;600&family=Atkinson+Hyperlegible+Next:wght@400;700&display=swap">
<style>
:root{--c-bg:#ffffff;--c-surface:#ffdc4a;--c-ink:#16264d;--c-muted:#3d4a6b;--c-accent:#16264d;--c-accent-ink:#ffffff;--c-line:#16264d;
--font-head:"Besley",Georgia,serif;--font-body:"Atkinson Hyperlegible Next",Verdana,sans-serif;--w-head:500;--size-base:20px;--scale:1.28;--measure:34em;--leading:1.55;--space:8px;--radius:0px;--shadow:none;--motion:1;--gut:clamp(20px,4.6vw,78px)}
@media (prefers-reduced-motion:reduce){:root{--motion:0}}*{box-sizing:border-box}
body{margin:0;background:var(--c-bg);color:var(--c-ink);font:var(--size-base)/var(--leading) var(--font-body);overflow-x:clip}h1,h2,h3{font-family:var(--font-head);font-weight:var(--w-head);line-height:1.02;letter-spacing:-.03em;margin:0;text-wrap:balance}p{margin:0;max-width:var(--measure)}p+p{margin-top:1em}a{color:inherit;text-underline-offset:.2em}img{display:block;width:100%;height:100%;object-fit:cover}:focus-visible{outline:4px solid var(--c-accent);outline-offset:4px}
.btn{display:inline-flex;align-items:center;min-height:62px;padding:0 32px;background:var(--c-accent);color:var(--c-accent-ink);text-decoration:none;font-weight:700;font-size:21px;border-radius:var(--radius);white-space:nowrap}
/* one color field, one sentence, and the drawing that explains the business. The line is the day; it runs on down the page */
.hi{background:var(--c-surface);padding:28px var(--gut) 0;position:relative;overflow:hidden}.hi .bar{display:flex;justify-content:space-between;gap:20px;font-weight:700}.hi h1{font-size:clamp(48px,7.6vw,128px);line-height:.96;max-width:9.6em;padding:clamp(52px,8vw,120px) 0 0}.hi .row{display:flex;flex-wrap:wrap;gap:26px 60px;align-items:center;margin-top:34px;position:relative;z-index:1}.hi .row p{max-width:25em;font-size:clamp(20px,1.6vw,25px);line-height:1.42}
.hi svg{display:block;width:calc(100% + 2*var(--gut));margin:-3vw calc(-1*var(--gut)) 0;height:auto}
/* the visit, minute by minute: the clock is on the left, and the space between rows is the time it takes */
.visit{padding:clamp(56px,7vw,110px) var(--gut) clamp(70px,8vw,130px);display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:0 20px}.visit h2{grid-column:1/5;font-size:clamp(38px,4.3vw,72px);position:sticky;top:40px;align-self:start}.visit ol{grid-column:6/13;list-style:none;margin:0;padding:0;border-left:6px solid var(--c-line)}
.visit li{position:relative;padding:0 0 var(--gap,60px) 44px}.visit li:last-child{padding-bottom:0}.visit li:before{content:"";position:absolute;left:-17px;top:.32em;width:28px;height:28px;border-radius:50%;background:var(--c-surface);border:6px solid var(--c-line)}.visit time{display:block;font-weight:700}.visit h3{font-size:clamp(28px,2.7vw,44px);line-height:1.1;margin:2px 0 10px}
/* money and time in one sentence each, at reading size */
.plain{background:var(--c-ink);color:#fff;padding:clamp(70px,8vw,130px) var(--gut)}.plain p{font:500 clamp(32px,4.4vw,74px)/1.13 var(--font-head);letter-spacing:-.028em;max-width:19em;text-wrap:balance}.plain p+p{margin-top:.55em}.plain b{font-weight:500;color:var(--c-surface)}
.who{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:40px 20px;padding:clamp(70px,8vw,130px) var(--gut)}.who h2{grid-column:1/13;font-size:clamp(38px,4.3vw,72px)}.who div{grid-column:1/7}.who blockquote{grid-column:8/13;margin:0;font:500 clamp(26px,2.2vw,36px)/1.25 var(--font-head)}.who cite{display:block;font:400 19px/1.5 var(--font-body);margin-top:16px}
.end{background:var(--c-surface);padding:clamp(56px,6vw,100px) var(--gut) 34px}.end a.big{display:block;font:500 clamp(44px,9.2vw,152px)/1 var(--font-head);letter-spacing:-.045em;text-decoration-thickness:4px;white-space:nowrap}.end p{margin:22px 0 clamp(40px,5vw,80px)}.end small{display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px 40px;font-size:17px;border-top:3px solid var(--c-line);padding-top:16px}
@media (max-width:820px){.hi .bar span:last-child{display:none}.hi svg{width:190%;margin-left:-60%;margin-top:10px}.visit h2,.visit ol,.who div,.who blockquote{grid-column:1/-1;position:static}.visit h2{margin-bottom:40px}.visit ol{margin-left:14px}.visit li{padding-left:32px}}
</style></head><body>
<header class="hi"><div class="bar"><span>Halden Physio</span><span>Knees, hips and backs. Tacoma, Washington</span></div><h1>You will know what is wrong before you put your shoes back on.</h1><div class="row"><a class="btn" href="tel:+12535550144">Call (253) 555-0144</a><p>One room, one physio, fifty minutes. Here is every minute of it.</p></div>
<svg viewBox="0 0 1440 330" role="img" aria-label="A path that climbs steps, bends at a knee and runs on"><path d="M-20 316H330V226H560V136H790C900 136 910 316 1040 316H1460" fill="none" stroke="#16264d" stroke-width="26" stroke-linejoin="round"/><circle cx="790" cy="136" r="58" fill="#ffdc4a" stroke="#16264d" stroke-width="26"/><circle cx="1210" cy="316" r="58" fill="#ffdc4a" stroke="#16264d" stroke-width="26"/></svg></header>
<main><section class="visit"><h2>Your first fifty minutes</h2><ol>
<li style="--gap:44px"><time>10:00</time><h3>You sit down</h3><p>Where it hurts, since when, and what you have stopped doing because of it. No forms on a clipboard.</p></li>
<li style="--gap:104px"><time>10:10</time><h3>You move, Ingrid watches</h3><p>Walk to the door. Stand on one leg. Get up from the low chair. She will ask you to do the thing you have been avoiding, once.</p></li>
<li style="--gap:84px"><time>10:30</time><h3>She shows you on the skeleton</h3><p>His name is Walter. She points at the part, says what it is called, and says it again in English.</p></li>
<li><time>10:45</time><h3>You leave with two exercises</h3><p>Not eleven. Two, written down, with how long before you should notice something. If you should see a surgeon, she tells you that instead.</p></li></ol></section>
<section class="plain"><p>The first visit is <b>$140</b>. After that it is <b>$95</b>.</p><p>Most people come <b>four times</b>. If you are not better by the third, we talk about why.</p></section>
<section class="who"><h2>Ingrid Halden, twenty-two years of knees</h2><div><p>She ran the rehab floor at a hospital for eleven years, then got tired of twelve-minute appointments. There is no front desk here. When the phone rings during your visit, it rings.</p></div><blockquote>I went in for my knee and she fixed the way I carry groceries.<cite>Dolores, 71</cite></blockquote></section></main>
<footer class="end"><a class="big" href="tel:+12535550144">253 555-0144</a><p>Leave a message if she is with someone. She calls back the same day.</p><small><span>Halden Physio, 608 St. Helens Avenue, Tacoma. Ground floor, no steps.</span><span>Not for emergencies. If you cannot put weight on it, go to the hospital first.</span></small></footer></body></html>
''',
    "workbench": r'''<!doctype html>
<html lang="en" data-eyebrows="off" data-head-italic="off" data-buttons="solid" data-photo="natural" data-hero="stacked" data-texture="none" data-density="compact" data-theme="light">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Teller Clay, pots made in twos and threes</title><meta name="description" content="Pots by Ada Teller, Marfa, Texas. Thirty at a time, each one numbered.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;500&display=swap">
<style>
:root{--c-bg:#d3d6d3;--c-surface:#ffffff;--c-ink:#161817;--c-muted:#3f4442;--c-accent:#161817;--c-accent-ink:#ffffff;--c-line:#161817;
--font-head:"Schibsted Grotesk","Helvetica Neue",Arial,sans-serif;--font-body:"Schibsted Grotesk","Helvetica Neue",Arial,sans-serif;--w-head:400;--size-base:18px;--scale:1.3;--measure:34em;--leading:1.42;--space:8px;--radius:0px;--shadow:none;--motion:1;--gut:clamp(14px,1.7vw,28px)}
@media (prefers-reduced-motion:reduce){:root{--motion:0}}*{box-sizing:border-box}
body{margin:0;background:var(--c-bg);color:var(--c-ink);font:var(--size-base)/var(--leading) var(--font-body);overflow-x:clip}h1,h2,h3{font-family:var(--font-head);font-weight:var(--w-head);line-height:1;letter-spacing:-.045em;margin:0;text-wrap:balance}p{margin:0;max-width:var(--measure)}p+p{margin-top:.9em}a{color:inherit;text-underline-offset:.2em}img{display:block;width:100%;height:100%;object-fit:cover}figure{margin:0}:focus-visible{outline:3px solid var(--c-accent);outline-offset:3px}
/* the work first. Words sit in the gaps the pictures leave */
.wall{padding:var(--gut);display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:var(--gut);grid-auto-flow:dense}
.wall h1{grid-column:1/8;font-size:clamp(44px,6.9vw,124px);line-height:.92;padding:0 0 .3em}.wall .top{grid-column:8/13;display:flex;justify-content:space-between;align-self:start;font-weight:500;gap:20px}
.p{position:relative}.p figcaption{display:grid;grid-template-columns:3.2em minmax(0,1fr) auto;gap:0 10px;padding:10px 0 26px;line-height:1.35}.p.sold figcaption span:last-child{text-decoration:line-through}
.p1{grid-column:1/8}.p1 .shot{aspect-ratio:7/6}.p2{grid-column:8/13;align-self:end}.p2 .shot{aspect-ratio:5/6}.p3{grid-column:1/5}.p3 .shot{aspect-ratio:4/5}.note{grid-column:5/9;align-self:center;padding:0 0 26px clamp(0px,1vw,16px);font-size:clamp(22px,1.95vw,32px);line-height:1.24;letter-spacing:-.02em}.p4{grid-column:9/13;align-self:end}.p4 .shot{aspect-ratio:1}
/* one very large picture of the hands, and what the hands do */
.hands{position:relative;background:var(--c-ink);color:#fff}.hands .shot{height:min(92vh,960px)}.hands div.t{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:20px var(--gut);padding:26px var(--gut) clamp(60px,7vw,110px)}.hands h2{grid-column:1/8;font-size:clamp(38px,5vw,88px)}.hands .t div{grid-column:8/13}
/* how to buy: the ledger */
.buy{padding:clamp(60px,7vw,110px) var(--gut) var(--gut);display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:30px var(--gut)}.buy h2{grid-column:1/8;font-size:clamp(38px,5vw,88px)}.buy table{grid-column:8/13;border-collapse:collapse;width:100%}.buy td{border-top:1px solid var(--c-line);padding:11px 0 13px;vertical-align:top}.buy td+td{text-align:right;padding-left:16px}.buy a.m{grid-column:1/-1;font-size:clamp(34px,8.8vw,158px);letter-spacing:-.06em;line-height:1;text-decoration-thickness:.035em;margin-top:clamp(40px,6vw,100px);white-space:nowrap}
@media (max-width:760px){.wall h1,.wall .top,.p1,.hands h2,.hands .t div,.buy h2,.buy table{grid-column:1/-1}.wall .top{grid-row:1}.p2{grid-column:3/13}.p3{grid-column:1/9}.note{grid-column:1/-1;padding:0 0 26px}.p4{grid-column:4/13}.hands .shot{height:110vw}}
</style></head><body><main>
<section class="wall"><h1>Pots, made in twos and threes, then never again.</h1><div class="top"><span>Teller Clay, Marfa</span><a href="mailto:ada@tellerclay.example">Write to Ada</a></div>
<figure class="p p1"><div class="shot"><img src="img/workbench-hero.jpg" alt="Five stoneware cups with raw clay feet" data-shot="Your best recent piece or project. Plain background, daylight from one side, room around it."></div><figcaption><span>214</span><span>Five cups, raw at the foot. They sit flat and hold a lot.</span><span>$190</span></figcaption></figure>
<figure class="p p2 sold"><div class="shot"><img src="img/workbench-a.jpg" alt="Three small gray bottles" data-shot="A second piece, a different shape and a darker ground. Upright."></div><figcaption><span>211</span><span>Bottles, for one stem each</span><span>$240</span></figcaption></figure>
<figure class="p p3"><div class="shot"><img src="img/workbench-b.jpg" alt="A stack of blue plates" data-shot="Something in use or in a stack. Close."></div><figcaption><span>207</span><span>Six plates. The blue is the last of a glaze I cannot buy now.</span><span>$320</span></figcaption></figure>
<p class="note">I make about thirty pieces a month. When a batch comes out of the kiln I number it, photograph it on the back step, and put it here. When it is gone it is gone.</p>
<figure class="p p4"><div class="shot"><img src="img/workbench-c.jpg" alt="Cups on a pale shelf" data-shot="A detail: an edge, a join, a surface. Very close."></div><figcaption><span>203</span><span>The same cup, looked at for longer</span><span>$42</span></figcaption></figure></section>
<section class="hands"><div class="shot"><img src="img/workbench-d.jpg" alt="Hands shaping a pot on a wheel" data-shot="Your hands doing the work, filling the frame. Dirt is good."></div><div class="t"><h2>Dug forty miles from here, and it shows.</h2><div><p>The clay has iron and sand in it. It cracks more than the bought kind and it takes a year to settle. I lose one pot in four.</p><p>The ones that make it do not mind the dishwasher.</p></div></div></section>
<section class="buy"><h2>To buy one, tell me its number.</h2><table><tr><td>Shipping, anywhere in the lower 48</td><td>$18</td></tr><tr><td>If it breaks on the way</td><td>I make another</td></tr><tr><td>Made for you</td><td>From $400, by May</td></tr><tr><td>The studio</td><td>Saturdays, ten to two</td></tr></table><a class="m" href="mailto:ada@tellerclay.example">ada@tellerclay.example</a></section></main></body></html>
''',
}
