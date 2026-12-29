#!/usr/bin/env python3
"""Read-only network, disposable browser context; no game login/actions. Run with an installed Chromium + playwright."""
import argparse, json, os, shutil, tempfile, time
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from urllib.parse import quote
from playwright.sync_api import sync_playwright

def run(path, executable):
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(path.parent)))
    Thread(target=server.serve_forever,daemon=True).start()
    origin=f'http://127.0.0.1:{server.server_port}'; url=origin+'/'+quote(path.name)
    source=path.read_text(encoding='utf-8')
    errors=[]
    with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=executable,headless=True,args=['--disable-dev-shm-usage','--no-sandbox'])
        context=browser.new_context(viewport={'width':1366,'height':900},accept_downloads=True)
        context.route('**/*',lambda r: r.continue_() if r.request.url.startswith(origin+'/') or r.request.url.startswith(('blob:','data:','about:')) else r.abort())
        page=context.new_page();page.on('pageerror',lambda err:errors.append(getattr(err,'stack',None) or str(err)));page.on('dialog',lambda dialog:dialog.accept())
        try:
            page.goto(url,wait_until='domcontentloaded',timeout=60000)
            page.wait_for_selector('#bcalc',state='attached',timeout=30000)
            assert 'HAP' in page.title() or 'TW' in page.title(), page.title()
            assert page.locator('#speed').count()==1
            print('PASS application loads / calculator controls present')
            if 'RC11 FIX1' in page.title():
                page.locator('[data-tab="growth"]').first.click()
                page.locator('#hap108Warehouse').wait_for(state='visible',timeout=15000)
                page.locator('#hap108Warehouse summary').click()
                assert page.locator('#hap108Warehouse tbody tr').count()==30
                assert '400' in page.locator('#hap108Warehouse tbody tr').last.inner_text()
                print('PASS warehouse table is visible and contains all 30 levels')
                page.locator('[data-tab="build"]').first.click()
            # Full browser check applies when the new candidate is actually in index.html.
            if 'function rc8NearestIndex(' not in source:
                print('LEGACY: RC8 map and backup smoke checks not applicable to this published application')
                assert not errors,errors
                return
            if 'function rc9Precision(' in source:
                assert page.locator('#hapRC9Clock').count()==1
                assert page.locator('#hapRC9Official').count()==1
                # Fake XML only in this isolated test, never in the app's normal data pipeline.
                result=page.evaluate("""()=>{const x=rc9OfficialTable('units','<config><spear><speed>18.000</speed><attack>10</attack></spear></config>');let bad=0;for(const xml of ['<foo/>','<!DOCTYPE x><config/>','<config><spear><speed>abc</speed></spear></config>','<config><spear><speed>1</speed><speed>2</speed></spear></config>']){try{rc9OfficialTable('units',xml)}catch(e){bad++}}return [x.rows[0].data.speed,x.rows[0].data.carry??null,bad]}""")
                assert result==['18.000',None,4],result
                page.locator('#rc9ManualClock').evaluate("(el)=>{el.value='2030-01-02 12:00:00';el.dispatchEvent(new Event('input',{bubbles:true}))}")
                page.locator('#rc9ManualSample').evaluate('(el)=>el.click()')
                assert not page.locator('#rc9ApplyClock').is_disabled()
                page.locator('#rc9ApplyClock').evaluate('(el)=>el.click()')
                assert page.locator('#opNow').input_value().startswith('02/01/2030 12:00:0')
                page.locator('#rc9ClearClock').evaluate('(el)=>el.click()')
                assert page.locator('#opNow').input_value()==''
                print('PASS RC9 actual browser DOM, manual game-clock calibration and raw official XML parser')
            if 'function rc10BuildModel(' in source:
                # These are deliberately synthetic, isolated network fixtures, NOT live server claims.
                host="ptc1.tribalwars.com.pt"
                units='<config>'+''.join(f'<{k}><speed>{v}</speed></{k}>' for k,v in {'spear':'7.2','sword':'8.8','spy':'3.6','light':'4','ram':'12','snob':'14'}.items())+'</config>'
                buildings='<config>'+''.join(f'<{k}><max_level>{v}</max_level></{k}>' for k,v in {'main':30,'farm':30,'storage':30,'wood':30,'stone':30,'iron':30,'snob':3}.items())+'</config>'
                def response(xml):
                    return lambda route: route.fulfill(status=200,headers={'Access-Control-Allow-Origin':'*','Content-Type':'application/xml'},body=xml)
                page.route('https://'+host+'/interface.php?func=get_unit_info',response(units))
                page.route('https://'+host+'/interface.php?func=get_building_info',response(buildings))
                result=page.evaluate("""async()=>{const p=wpParse('<config><speed>5</speed><unit_speed>0.5</unit_speed><game><archer>0</archer><knight>0</knight></game><snob><gold>0</gold></snob></config>','ptc1.tribalwars.com.pt','synthetic browser fixture');wpApply(p,false,wpDefaults(p));const ok=await rc10SyncWorld();$('b-snob').value='2';const snapshot=[ok,rc10Limit('snob'),rc10Rate('spear').source,rc10TravelSeconds([0,0],[3,4],'spear',5,.5),$('b-snob').value];wpApply(null,false,wpDefaults(null));snapshot.push(rc10Limit('snob'),$('b-snob').value);$('b-snob').value='0';all();return snapshot}""")
                assert result==[True,3,'official',2160,'2',1,'2'],result
                print('PASS RC10 browser synchronization with synthetic XML, official-speed interpretation, and no truncation on world change')
            seed=page.evaluate("""async()=>{const host='pt119.tribalwars.com.pt',time=Date.now()-10000,raw={ally:'10,TestOwn,OWN,1,1,100,100,1\\n20,TestOther,OTHER,1,1,200,200,2\\n',player:'100,TestPlayer,10,1,100,1\\n200,OtherPlayer,20,1,200,2\\n',village:'1,TestVillage,10,20,100,100,0\\n2,OtherVillage,11,21,200,200,0\\n3,Barbarian,12,22,0,50,0\\n'};localStorage.setItem('hap-ci-check','original');return await new Promise((ok,no)=>{const r=indexedDB.open('hap-tribos-mapper-v1',1);r.onupgradeneeded=()=>{if(!r.result.objectStoreNames.contains('worlds'))r.result.createObjectStore('worlds')};r.onerror=()=>no(r.error);r.onsuccess=()=>{const d=r.result,t=d.transaction('worlds','readwrite');t.objectStore('worlds').put({raw,time,world:host,source:'manual'},host);t.oncomplete=()=>{d.close();ok(true)};t.onerror=()=>no(t.error)}})}""")
            assert seed
            page.locator('[data-view="mapper"]').first.click()
            page.locator('#hapMapper').wait_for(state='visible',timeout=15000)
            # A.82 intentionally collapses the map profile on successful open. Exercise the visible Profile control.
            if not page.locator('#hapMapHost').is_visible():
                page.locator('#hap73Profile').click()
            page.locator('#hapMapHost').wait_for(state='visible',timeout=15000)
            print('PASS actual map profile can be opened via Profile control')
            page.locator('#hapMapHost').fill('pt119.tribalwars.com.pt');page.locator('#hapMapPlayer').fill('100')
            page.locator('#hapMapOrigin').fill('010|020');page.locator('#hapMapOpen').click()
            page.wait_for_function("()=>document.querySelector('#hapMapFrame')?.contentWindow?.HAP_MAP_STARTUP?.state().count === 3",timeout=30000)
            frame=page.frame_locator('#hapMapFrame')
            frame.locator('[data-id="top"]').evaluate('(el)=>el.click()')
            page.wait_for_function("()=>document.querySelector('#hapMapFrame').contentDocument.body.innerText.includes('OWN')",timeout=15000)
            print('PASS actual iframe loads 3 synthetic villages from real IndexedDB; Top 10 opens')
            # Trigger the existing backup export using the actual UI; check downloaded JSON.
            details=page.locator('details').filter(has=page.locator('[data-a="save"]')).last
            details.locator('summary').first.evaluate('(el)=>{if(!el.parentElement.open)el.click()}')
            with page.expect_download(timeout=30000) as dl:
                details.locator('[data-a="save"]').evaluate('(el)=>el.click()')
            download=dl.value; target=Path(td)/'backup.json';download.save_as(str(target)); backup=json.loads(target.read_text())
            assert backup['data']['records']['hap-ci-check']=='original'
            assert any(row[0]=='pt119.tribalwars.com.pt' and row[1]['raw']['village'].startswith('1,TestVillage') for row in backup['data']['cache'])
            assert backup['integrity']['algorithm']=='SHA-256'
            print('PASS actual integral export contains localStorage + IndexedDB fixture and SHA-256')
            page.evaluate("localStorage.setItem('hap-ci-check','modified')")
            with page.expect_navigation(wait_until='domcontentloaded',timeout=30000):
                details.locator('input[type=file]').set_input_files(str(target))
            page.wait_for_function("localStorage.getItem('hap-ci-check')==='original'",timeout=15000)
            print('PASS actual restoration with reload preserves original localStorage fixture')
            assert not errors,errors
        finally:
            context.close();browser.close();server.shutdown()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('--executable',default=os.getenv('CHROME_BIN') or shutil.which('google-chrome') or shutil.which('chromium'));a=p.parse_args()
    run(a.html.resolve(),a.executable)
