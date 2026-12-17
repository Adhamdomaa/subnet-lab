"""Cross-check the JavaScript embedded in index.html with Python ipaddress."""
import ipaddress as ip
import json
from pathlib import Path
import random
import subprocess

rng = random.Random(981)
html = (Path(__file__).resolve().parents[1]/'index.html').read_text(encoding='utf8')
script = html.rsplit('<script>',1)[1].split('</script>')[0].rstrip()
assert script.endswith('}')
cases, expected, groups, covers = [], [], [], []
for p in range(33):
    for addr in [0,1,2**31,2**32-1]+[rng.randrange(2**32) for _ in range(96)]:
        n = ip.IPv4Network((addr,p),strict=False)
        cases.append(f'{ip.IPv4Address(addr)}/{p}')
        expected.append([int(n[0]),int(n[-1]),int(n.netmask),int(n.hostmask),
                         int(n[1 if p<31 else 0]),int(n[-2 if p<31 else -1]),
                         n.num_addresses-(2 if p<31 else 0)])
for j in range(200):
    nets = [ip.IPv4Network((rng.randrange(2**32),rng.randint(1,32)),strict=False)
            for _ in range(16)]
    nets.extend([nets[0], ip.IPv4Network('0.0.0.0/32'),ip.IPv4Network('255.255.255.255/32')])
    groups.append(list(map(str,nets)))
    covers.append(list(map(str,ip.collapse_addresses(nets))))
# Minimal DOM stand-ins exercise event handlers without claiming visual coverage.
setup = """
const assert=require('node:assert/strict');
const [cases,groups]=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const elements={},location={hash:''},scrollTo=()=>{},addEventListener=()=>{};
const document={addEventListener,querySelectorAll:()=>[],
 getElementById:id=>elements[id]??={style:{},setAttribute(){},addEventListener(k,f){this[k]=f},
 insertAdjacentHTML(){},replaceChildren(){this.innerHTML=this.textContent=''}}};
"""
checks = """
const results=cases.map(s=>{
 setCalc(s);
 const {net,bc,m,wc,first,last,hosts,p,ip}=cur;
 assert.deepEqual(parse(n2ip(ip)+' '+n2ip(m)),{ip,p});
 if(p>=31)assert.ok($('cans').innerHTML.includes('—'));
 return [net,bc,m,wc,first,last,hosts];
});
const covers=groups.map(g=>{
 $('sumin').value=g.join(','); renderSum();
 if($('exactBox').hidden)return [$('sumres').textContent];
 return $('exact').textContent.split('\\n');
});
setCalc('١٩٢.١٦٨.١.٢٥٠/٢٦');
assert.ok($('csteps').innerHTML.includes('192.168.2.0'));
for(const [s,word] of [["10.0.0.0/24","الشبكة"],["10.0.0.255/24","Broadcast"],["10.0.0.2/24","مدى"]]){setCalc(s);assert.ok($("ipRole").textContent.includes(word))}
for(const bad of ['1.2.3.4/33','1.2.3.4 255.0.255.0','256.0.0.0/8','1.2/3','']){
 setCalc(bad); assert.equal(cur,null); assert.ok($('cres').hidden);
}
$('sumin').value='10.0.0.0/24,bad';renderSum();assert.equal($('sumres').textContent,'—');
$('sumin').value='10.0.0.0/24،10.0.1.0/24';renderSum();assert.equal($('sumres').textContent,'10.0.0.0/23');
assert.ok(vlast.includes('192.168.10.112/30'));
$('vbase').value='bad';renderV();assert.equal(vlast,'');assert.ok($('vcopy').disabled);
$('vbase').value='10.0.0.0/22';renderV();$('vex').click();$('vundo').click();
assert.equal($('vbase').value,'10.0.0.0/22');
for(const h of ['0','3.5','-1','']){st.rows[0].h=h;renderV();assert.ok($('vcopy').disabled)}
$('sn').value='3.5';renderS();assert.equal($('sout').innerHTML,'');
$('sn').value='3';renderS();assert.equal($('sout').innerHTML.match(/class="nt"/g).length,4);
console.log(JSON.stringify([results,covers]));
}
"""
out = subprocess.check_output(['node','-e',setup+script[:-1]+checks],
                              input=json.dumps([cases,groups]),text=True)
actual, merged = json.loads(out)
assert actual == expected
assert merged == covers
print('Passed 3300 IPv4 cases, 200 exact covers and input/undo checks.')
