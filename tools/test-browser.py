"""UI integration test using a simulated YouTube IFrame API. Requires playwright and Chromium."""
import argparse, http.server, threading, functools, pathlib, shutil
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
MOCK=r'''window.__loads=[];window.YT={PlayerState:{PLAYING:1,PAUSED:2,BUFFERING:3,ENDED:0},Player:class{constructor(id,o){this.o=o;const u=new URL(id.src);this.id=u.pathname.split('/').pop();this.pos=Number(u.searchParams.get('start'));this.duration=1320;window.__loads.push(this.id);window.__player=this;const f=id;f.title='Simulated YouTube player';f.srcdoc='<body style="background:#111;color:#aaa;display:grid;place-items:center;height:100vh;margin:0;font:20px sans-serif">PLAYER SIMULADO</body>';f.removeAttribute('src');this.f=f;setTimeout(()=>o.events.onReady({target:this}),30);}getIframe(){return this.f;}setVolume(v){this.volume=v;}mute(){this.muted=true;}unMute(){this.muted=false;}playVideo(){this.o.events.onStateChange({data:1,target:this});}pauseVideo(){this.o.events.onStateChange({data:2,target:this});}getCurrentTime(){return this.pos;}getDuration(){return this.duration;}destroy(){this.f.remove();}end(){this.o.events.onStateChange({data:0,target:this});}error(){this.o.events.onError({data:150,target:this});}}};setTimeout(()=>window.onYouTubeIframeAPIReady(),40);'''
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT/'site')))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
p=argparse.ArgumentParser();p.add_argument('--screenshots',type=pathlib.Path);a=p.parse_args()
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://www.youtube.com/iframe_api',lambda route:route.fulfill(content_type='text/javascript',body=MOCK));page.goto(url);page.wait_for_function("document.querySelectorAll('#channels button').length > 3");assert page.locator('#program-title').inner_text()=='A TV está desligada'
 if a.screenshots:
  a.screenshots.mkdir(parents=True,exist_ok=True);page.screenshot(path=str(a.screenshots/'desktop.png'),full_page=True)
 page.locator('#start').click();page.wait_for_function('window.__loads?.length===1');page.wait_for_function("document.querySelector('#signal-readout').textContent.includes('NO AR')");
 page.locator('#crt-toggle').click();assert page.locator('#tv').evaluate("el=>el.classList.contains('crt-on')")
 # Adjust volume without replacing player or channel buttons.
 page.evaluate("window.__firstButton=document.querySelector('#channels button')");page.locator('#vol-down').click();assert page.evaluate("window.__player.volume===55 && window.__firstButton===document.querySelector('#channels button')")
 # Era, number, commercial, next, and control state.
 page.locator('[data-era-choice="2000"]').click();page.wait_for_function('window.__loads.length===2');page.locator('#channel-input').fill('44');page.locator('#direct-channel button').click();page.wait_for_function("document.querySelector('#channel-name').textContent.includes('Jetix') && window.__loads.length===3");page.wait_for_timeout(100)
 assert page.locator('#snow').is_hidden();page.locator('#favorite').click();assert page.locator('#favorite').get_attribute('aria-pressed')=='true';page.evaluate('window.__player.end()');page.wait_for_function("document.querySelector('#mode-badge').textContent==='INTERVALO' && window.__loads.length===4");assert page.evaluate("window.__player.id==='Zr0WfYyDf5w'");page.evaluate('window.__player.end()');page.wait_for_function("document.querySelector('#mode-badge').textContent==='CLÁSSICO' && window.__loads.length===5");
 # Rapid channel selection should only instantiate final player.
 page.evaluate("document.querySelector('[data-channel=cultura]').click();document.querySelector('[data-channel=music]').click();document.querySelector('[data-channel=fox]').click()");page.wait_for_function('window.__loads.length===6');page.wait_for_timeout(350);assert page.evaluate('window.__loads.length===6');assert 'Jetix' in page.locator('#channel-name').inner_text()
 page.locator('#menu-btn').click();page.locator('#snow-enabled').uncheck();page.locator('#sounds').uncheck();page.locator('#close-menu').click();page.locator('#power').click();assert page.locator('#player-shell').is_hidden();assert page.locator('#snow').is_hidden();page.reload();page.wait_for_function("document.querySelector('#channel-name').textContent.includes('Jetix')");assert page.locator('#crt-toggle').get_attribute('aria-pressed')=='true';assert page.locator('#favorite').get_attribute('aria-pressed')=='true';assert not page.locator('#sounds').is_checked();assert not page.locator('#snow-enabled').is_checked();
 page.locator('#guide-search').fill('zzzz-inexistente');assert 'Nenhum resultado' in page.locator('#guide-list').inner_text();page.locator('#guide-search').fill('');
 page.locator('#start').click();page.wait_for_function('window.__loads.length===1');page.wait_for_timeout(100);page.evaluate('window.__player.error()');page.wait_for_function('window.__loads.length===2',timeout=5000);assert not errors,errors
 if a.screenshots:page.screenshot(path=str(a.screenshots/'desktop-playing.png'),full_page=True)
 mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True);mobile.goto(url);mobile.wait_for_function("document.querySelectorAll('#channels button').length>3");assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
 if a.screenshots:mobile.screenshot(path=str(a.screenshots/'mobile.png'),full_page=True)
 browser.close()
server.shutdown();print('PASS: Chromium, controles, CRT, volume, intervalos, sintonia rápida, favoritos, memória, erro 150, busca e largura móvel (player simulado).')
