# Opened on another real date: every newsletter name matches its dates, and the Reports year lists follow.
import os,re
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
base='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))
fails=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
MN=['January','February','March','April','May','June','July','August','September','October','November','December']
with sync_playwright() as p:
    b=p.chromium.launch()
    for today in ['2026-12-12','2027-03-10','2028-02-29','2028-08-31']:
        pg=b.new_page(viewport={'width':1280,'height':900}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(base+'?today='+today)
        iss=pg.evaluate("window.__demo.getData().issues")
        check(iss is not None,today+': issues readable')
        if iss:
            ok=all(i['name']==MN[int(i['publishDate'][5:7])-1]+' '+i['publishDate'][:4]+' newsletter' for i in iss)
            check(ok and len({i['name'] for i in iss})==len(iss),today+': every newsletter name matches its publish date %s'%[(i['name'],i['publishDate']) for i in iss])
            iss3=iss[:3]; ms=[int(i['publishDate'][:4])*12+int(i['publishDate'][5:7]) for i in iss3]
            check(all(ms[k+1]-ms[k]==1 for k in range(len(ms)-1)),today+': newsletters are in consecutive months, no gaps or repeats %s'%ms)
            check(iss[3]['state']=='Published' and iss[3]['publishDate']<iss[0]['publishDate'],today+': an older published newsletter keeps Past from being empty')
            check((iss[0]['state']=='Published' and iss[0]['publishedOn']<=today) or (iss[0]['state']=='Approved' and iss[0]['publishDate']>today),today+': the first newsletter is published by today, or approved and waiting to publish')
            check(all(i['deadline']<=i['approvalDue']<=i['publishDate'] for i in iss),today+': deadline, approval and publish dates stay in order')
            ps=pg.evaluate("window.__demo.getData().today")
            check(ps==today,today+': Pretend today is the date given')
            pg.click('#staff-link'); pg.click('[data-signin="noor.haddad@example.com"]'); pg.click('nav [data-view=reports]'); pg.wait_for_timeout(150)
            ys=pg.evaluate("[...document.querySelectorAll('#r-y1 option')].map(o=>o.value)")
            check(ys==sorted({i['publishDate'][:4] for i in iss}),today+': Reports year list follows the newsletters %s'%ys)
            nl=pg.evaluate("[...document.querySelectorAll('#r-issue option')].map(o=>o.textContent)")
            check(all(n=='All newsletters' or re.match(r'^(%s) \d{4}$'%'|'.join(MN),n) for n in nl),today+': Reports newsletter list uses the shifted names %s'%nl)
        check(not errs,today+': no page errors %s'%errs[:2])
        pg.close()
print('FAILS:',fails); raise SystemExit(1 if fails else 0)
