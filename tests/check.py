"""Run with python tests/check.py after installing Playwright and Chromium."""
from ipaddress import IPv4Network, collapse_addresses
from pathlib import Path
import random
from playwright.sync_api import sync_playwright

rng = random.Random(2026)
url = (Path(__file__).resolve().parents[1] / 'index.html').as_uri()
errors = []
with sync_playwright() as engine:
    browser = engine.chromium.launch()
    page = browser.new_page()
    page.set_default_timeout(3000)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url)
    assert not errors, errors
    page.click('#hok')
    addresses = [0, 2**32-1, 2**31, 1] + [rng.randrange(2**32) for _ in range(16)]
    cases, expected = [], []
    for p in range(33):
        for ip in addresses:
            net = IPv4Network((ip, p), strict=False)
            cases.append(f'{ip//2**24}.{ip>>16&255}.{ip>>8&255}.{ip&255}/{p}')
            expected.append([str(net),f'{net.num_addresses-(2 if p<31 else 0):,}',
                             str(net[-1]) if p<31 else '—',str(net[1 if p<31 else 0]),
                             str(net[-2 if p<31 else -1]),str(net.netmask),str(net.hostmask)])
    actual = page.evaluate("""values => values.map(v=>{
      const input=document.querySelector('#cin');
      input.value=v; input.dispatchEvent(new Event('input'));
      return [...document.querySelectorAll('#cans b,#ckv dd')].slice(0,7).map(x=>x.textContent);
    })""", cases)
    for x,a,b in zip(cases,actual,expected):
        assert a==b,(x,a,b)
    print(len(cases),'IPv4 results passed')
    for v in ['1.2.3.4/33','1.2.3.4 255.0.255.0','256.0.0.0/8','1.2/3','']:
        page.fill('#cin',v)
        assert page.is_hidden('#cres') and page.is_hidden('#binary')
    page.fill('#cin','١٩٢.١٦٨.١.٢٥٠ 255.255.255.192')
    assert page.inner_text('#cans .main b').strip()=='192.168.1.192/26'
    assert '192.168.2.0' in page.text_content('#csteps')
    page.click('a[href="#split"]')
    assert page.locator('#vtab .nt').all_text_contents()==['192.168.10.0/26','192.168.10.64/27','192.168.10.96/28','192.168.10.112/30']
    page.fill('#vbase','10.0.0.0/30')
    assert 'مفيش مكان' in page.inner_text('#vtab')
    page.fill('#vbase','bad')
    assert page.is_disabled('#vcopy') and not page.text_content('#vtab')
    page.fill('#vbase','10.0.0.0/22')
    page.click('#vex')
    page.click('#vundo')
    assert page.input_value('#vbase')=='10.0.0.0/22'
    for v in ['0','3.5','-1','']:
        page.fill('#vh0',v)
        assert page.is_disabled('#vcopy')
    page.fill('#vh0','50')
    page.click('button[data-m=equal]')
    page.fill('#sn','3.5')
    assert not page.text_content('#sout')
    page.fill('#sn','3')
    assert page.locator('#sout .nt').count()==4
    page.click('button[data-m=sum]')
    page.fill('#sumin','10.0.0.0/24,bad')
    assert page.text_content('#sumres')=='—'
    for _ in range(100):
        nets=[IPv4Network((rng.randrange(2**31),rng.randint(5,32)),strict=False) for _ in range(12)]
        nets.extend([nets[0],IPv4Network('0.0.0.0/32'),IPv4Network('255.255.255.255/32')])
        page.fill('#sumin',','.join(map(str,nets)))
        assert page.text_content('#exact').splitlines()==list(map(str,collapse_addresses(nets)))
    page.fill('#sumin','10.0.0.0/24،10.0.1.0/24')
    assert page.text_content('#sumres')=='10.0.0.0/23' and page.is_hidden('#exactBox')
    page.click('a[href="#practice"]')
    page.click('summary:has-text("نوع الأسئلة")')
    page.select_option('#ptype','same')
    assert page.is_hidden('#pform') and page.is_visible('#pch')
    page.click('#pchal')
    page.click('#pchal')
    assert page.is_hidden('#ptimer')
    for width in (320,390,1280):
        page.set_viewport_size({'width':width,'height':800})
        for tab in ('cheat','practice','split','calc'):
            page.click(f'a[href="#{tab}"]')
            page.wait_for_selector(f'section[data-v="{tab}"]')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), (width,tab)
    assert not errors,errors
    browser.close()
    print('100 exact covers, validation, splitting, practice and viewport checks passed')
