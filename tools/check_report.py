"""Run a local, disposable HTML smoke test with a supplied Chromium binary."""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from setscope.audit import audit
from setscope.output import read_json, render

CHECK = """
<script>
(async()=>{
 const ok=(x,msg)=>{if(!x)throw new Error(msg)};
 const all=s=>Array.from(document.querySelectorAll(s));
 const click=e=>e.dispatchEvent(new MouseEvent('click',{bubbles:true}));
 const results=()=>all('#list details').length;
 ok(results()===4,'findings');
 ok(all('[data-actor]').length===35,'map');
 click($('lang'));ok(document.documentElement.lang==='zh-CN','translation');
 $('search').value='DefaultDiffuse';$('search').dispatchEvent(new Event('input'));
 ok(results()===1,'texture search');
 const first=document.querySelector('#list details');first.open=true;
 await new Promise(done=>first.addEventListener('toggle',done,{once:true}));
 ok(first.innerText.includes('MI_Tile'),'material linkage');
 ok(all('.ref').length===29,'reverse references');
 $('search').value='';click(all('#tabs button')[1]);ok(results()===11,'inventory');
 click(all('#plot circle')[0]);ok(results()===1,'map filter');
 click($('clear'));ok(results()===11,'reset');
 click(all('#tabs button')[2]);ok(results()===8,'gone');
 ok(document.body.scrollWidth<=innerWidth,'horizontal overflow');
 document.body.setAttribute('data-smoke','pass');
})().catch(e=>document.body.setAttribute('data-error',String(e)));
</script>
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("browser", type=Path, help="Chrome, Chromium or Edge binary")
    browser = parser.parse_args().browser.resolve()
    report = audit(read_json(ROOT / "examples/after.json"), read_json(ROOT / "profiles/arcade.json"),
                   read_json(ROOT / "examples/before.json"))
    with tempfile.TemporaryDirectory() as td:
        page = Path(td) / "check.html"
        page.write_text(render(report).replace("</body>", CHECK + "</body>"), encoding="utf-8")
        for size in ["1360,980", "412,900"]:
            cmd = [str(browser), "--headless", "--disable-gpu", "--no-first-run", "--disable-background-networking",
                   "--disable-extensions", "--user-data-dir=" + str(Path(td) / "profile"),
                   "--window-size=" + size, "--virtual-time-budget=2000", "--dump-dom", page.as_uri() + "#en"]
            run = subprocess.run(cmd, capture_output=True, timeout=45)
            output = run.stdout.decode("utf-8", errors="replace")
            if run.returncode or '<body data-smoke="pass"' not in output:
                raise SystemExit("Report smoke test failed at " + size + " " + output.partition("<body")[2][:160])
            print(f"Report OK at {size}")


if __name__ == "__main__":
    main()
