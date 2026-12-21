"""Run with python preview/test_preview.py, Playwright and system Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).parent.resolve()
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=['--mute-audio'],executable_path='/usr/bin/chromium')
    p = browser.new_page(has_touch=True)
    errors = []
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.goto((root/'index.html').as_uri())
    p.set_default_timeout(3500)
    def tap(name):
        p.get_by_role('button', name=name, exact=True).tap()
    def check():
        assert p.evaluate("""() => [...document.querySelectorAll('main,dialog,button,header,section')]
          .filter(e=>e.offsetWidth).every(e=>e.scrollWidth<=e.clientWidth && e.scrollHeight<=e.clientHeight)""")
        assert not errors, errors
    tap('Menu')
    check()
    def shot(name):
        check()
        p.locator('main').screenshot(path=str(root/(name+'.png')))
    def flow(*names):
        for name in names:
            tap(name)
            check()
    flow('Close','Play or pause')
    shot('player')
    flow('≡ Library')
    shot('library')
    flow('Favorites','Back','Add favorite','Favorites','Low Water','≡ Library',
         'Artists','Signal Isles','Under the Ice','Menu','Playback','Play mode',
         'Sleep in 15 min','Sleep off','Back','Display','Battery %','Battery %',
         'Brightness','Brightness','Brightness','Brightness','Close')
    for source in ['USB DAC','Bluetooth DAC','USB storage']:
        flow('Menu','Inputs',source)
        assert p.locator('#volume').is_disabled()==(source=='USB storage')
        flow('Resume microSD')
        assert p.locator('#title').inner_text()=='Under the Ice'
    flow('Menu','Wireless','Bluetooth DAC','Simulate phone pairing','Decline',
         'Simulate phone pairing','Accept','Disconnect phone','Resume microSD')
    for output in ['4.4 mm','USB OTG','S/PDIF','3.5 mm']:
        flow('Menu','Outputs',output)
    flow('Menu','Wireless','Wi-Fi 2.4 GHz','Devices','Scan nearby','Cancel scan',
         'Scan nearby','Studio buds','Pair & connect','Retry','Cancel','Back',
         'Scan nearby','Abyss cans','Pair & connect','Disconnect','Connect')
    p.get_by_text('Connected',exact=True).wait_for()
    shot('bluetooth')
    flow('Forget device','Cancel','Forget device','Confirm removal','Close')
    assert p.evaluate("!bt.active && !bt.saved.size && state.output==='3.5 mm'")
    flow('Menu','Outputs','Bluetooth','Scan nearby','Close')
    p.wait_for_timeout(700)
    assert p.evaluate("bt.phase==='Idle' && !page")
    for value in range(201):
        p.locator('#volume').fill(str(value))
        assert p.locator('#level').inner_text()==f'{value} / 200'
    check()
    p.locator('#volume').fill('56')
    flow('≡ Library','SD Radio','Hardstyle','Next')
    assert p.locator('#station').inner_text()=='Hardcore'
    flow('Previous','Previous')
    assert p.locator('#station').inner_text()=='Mix'
    flow('≡ Stations','Music player')
    assert p.locator('#title').inner_text()=='Under the Ice'
    import tempfile
    import wave
    with tempfile.TemporaryDirectory() as folder:
        for name in ['Hardstyle/A - First','Hardstyle/B - Second','Hardcore/Signal Isles - Night Ferry',
                     'Deutscher-Krach/D - Very long track title that cannot fit','Other/E - Fifth']:
            path = Path(folder)/(name+'.wav')
            path.parent.mkdir(exist_ok=True)
            with wave.open(str(path),'wb') as wav:
                wav.setparams((1,2,8000,0,'NONE',''))
                wav.writeframes(bytes(32000))
        flow('≡ Library','SD Radio')
        p.locator('#files').set_input_files(folder)
        p.wait_for_function('radio.stations.length===4 && radio.stations[0].tracks.length===2')
        flow('Hardstyle')
        p.wait_for_function('radio.audio?.currentTime>0')
        first = p.locator('#song').inner_text()
        p.wait_for_function("title => document.getElementById('song').textContent!==title",arg=first)
        assert p.locator('#station').inner_text()=='Hardstyle'
        for key,station in [('plus','Hardcore'),('minus','Hardstyle')]:
            p.locator('#'+key).click(delay=680)
            assert p.locator('#station').inner_text()==station
            assert p.locator('#level').inner_text()=='56 / 200'
        flow('Next','Next','Previous')
        shot('radio')
        flow('Play or pause')
        assert p.evaluate('radio.audio===null')
        flow('Play or pause','≡ Stations','Music player')
        assert p.evaluate("!radio.active && !radio.audio && index===2")
    browser.close()
