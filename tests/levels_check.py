# Problems, warnings and info look the same everywhere (InterNova look, section 9).
import os
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))+'?today=2026-12-12'
fails=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
MAROON='rgb(155, 35, 53)'; NAVY='rgb(17, 29, 54)'; NEB='rgb(76, 104, 183)'
GOLD='rgb(245, 214, 152)'; BLACK85='rgba(38, 38, 38, 0.85)'
def st(pg,sel,head=None):
    return pg.evaluate("""([s,h])=>{const e=document.querySelector(s);if(!e)return null;const c=getComputedStyle(e),he=h?e.querySelector(h)||e:e,hc=getComputedStyle(he),hb=getComputedStyle(he,'::before'),dd=e.querySelector('.det,li,ul');return {color:hc.color,weight:hc.fontWeight,pre:hb.content,bg:c.backgroundColor,bar:c.borderLeftColor,w:c.borderLeftWidth,det:dd?getComputedStyle(dd).color:null,txt:e.innerText}}""",[sel,head])
def prob(m,name):
    check(m and m['color']==MAROON and int(m['weight'])>=700 and m['bar']==MAROON and m['w']=='6px' and m['bg']=='rgba(155, 35, 53, 0.1)' and (m['det'] in (None,BLACK85)),name+': problem headline is maroon bold on maroon ten percent with a maroon left bar, details black %s'%m)
def psum(m,name):
    check(m and m['color']==MAROON and int(m['weight'])>=700 and m['bg']=='rgb(255, 255, 255)' and m['w']=='2px' and m['bar']==MAROON,name+': the error summary is white with a 2px maroon border and a maroon heading %s'%m)
def pfield(m,name):
    check(m and m['color']==MAROON and int(m['weight'])>=600,name+': a field error is maroon text under the field %s'%m)
def warn(m,name):
    check(m and m['color']==NAVY and int(m['weight'])>=700 and m['bar']==GOLD and m['w']=='6px' and m['bg'] in ('rgba(245, 214, 152, 0.2)','rgb(253, 247, 234)') and 'Check' in m['txt'] and (m['det'] in (None,BLACK85)),name+': warning headline is navy bold starting Check on gold twenty percent with a gold left bar, details black %s'%m)
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1280,'height':900}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(url); pg.click('#send'); pg.wait_for_timeout(200)
    psum(st(pg,'#summary','h2'),'Form error summary')
    pfield(st(pg,'.fe:not(.hidden):not(:empty)'),'Field error')
    pg.click('#staff-link'); pg.click('[data-signin="maren.holt@example.com"]'); pg.click('nav [data-view=team]')
    pg.locator('#frep').check(); pg.wait_for_timeout(100)
    pg.locator('.story-row>summary').first.click(); pg.wait_for_timeout(150)
    m=st(pg,'.story-row[open] .notebox.rep'); check(m and m['bar']==NEB and m['w']=='6px' and pg.locator('.story-row[open] .notebox.rep[data-ic=info]').count()==1,'Possible repeat: an Info note, Nebula blue bar, marked info %s'%m)
    # accept without a category
    pg.locator('#frep').uncheck(); pg.wait_for_timeout(100)
    if not pg.locator('.story-row[open]').count(): pg.locator('.story-row>summary').first.click(); pg.wait_for_timeout(150)
    pg.locator('.story-row[open] [id^=ds-]').scroll_into_view_if_needed()
    pg.evaluate("document.querySelector('.story-row[open] [id^=ds-]').value=''")
    pg.locator('.story-row[open] [data-accept]').click(); pg.wait_for_timeout(150)
    psum(st(pg,'.story-row[open] .summary','h2'),'Accept without a category'); pfield(st(pg,'.story-row[open] p.err'),'Accept without a category field')
    check('Select a category.' in pg.inner_text('.story-row[open] p.err'),'The category error reads Select a category.')
    # info
    pg.click('nav [data-view=newsletters]'); pg.wait_for_timeout(100)
    pg.evaluate("document.body.insertAdjacentHTML('beforeend','<div id=zz class=wrap><main class=wrap><p class=\"notebox\" id=zi>x</p></main></div>')")
    m=st(pg,'#zi'); check(m and m['color']==NEB,'Info is Nebula blue %s'%m)
    check(not errs,'No page errors %s'%errs)
print('FAILS' if fails else 'ALL PASS'); raise SystemExit(1 if fails else 0)
