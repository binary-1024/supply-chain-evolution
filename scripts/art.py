"""Rasterize our own vector plate for print and for GitHub/social previews."""
from io import BytesIO
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
from engines import launch
from build import ROOT, get_data, read
from editions import Atlas, TITLE

PRINT = ROOT/'.cache/print'


def main():
    book = Atlas(get_data())
    PRINT.mkdir(parents=True, exist_ok=True)
    plate = read('assets/plate.svg')
    with sync_playwright() as p:
        browser = launch(p)
        page = browser.new_page(viewport={'width': 1200, 'height': 630}, device_scale_factor=3)
        page.goto((ROOT/'index.html').as_uri())
        page.evaluate('''(svg) => {
          document.body.innerHTML='<div id="plate">'+svg+'</div>';
          document.querySelector('#plate').style.width='1000px';
        }''', plate)
        page.add_style_tag(content="body{background:var(--paper)}.plate .note text{font-size:21px}")
        page.evaluate('document.fonts.ready')
        page.locator('#plate').screenshot(path=str(PRINT/'plate.png'))
        page.evaluate('''html=>document.body.innerHTML=html''', f'''
          <div id="card">
            <div class="rule-top">
              <div class="brand"><img width="40" height="40" src="assets/mark.svg"><span>Chain <em>Atlas</em></span></div>
              <div class="book">人工智能书房　 /　 第四册</div>
            </div>
            <div class="caption"><h1>{TITLE}</h1><div class="years">1955<i></i>2026</div></div>
            <div class="cover-plate">{plate}</div>
            <div class="rule-end"><span>从一卷源码磁带，到会调用工具的 Agent</span>
              <div>{len(book.topics)} 条脉络　 ·　 {len(book.events)} 个节点　 ·　 {len(book.refs)} 份资料</div>
            </div>
          </div>''')
        page.add_style_tag(content="""
        #card{padding:26px 58px 22px;width:1200px;height:630px;position:relative}
        #card>div:not(.cover-plate),.years{display:flex;align-items:center;justify-content:space-between}
        #card .brand span{font-size:35px}
        .book{font:560 19px/1.4 var(--serif);color:var(--green);letter-spacing:.04em}
        .rule-top{border-bottom:1px solid var(--rule);padding-bottom:14px}
        .caption{margin-top:19px}
        #card h1{font-size:60px;letter-spacing:.03em;line-height:1.25}
        .years{color:var(--red);gap:18px;font:520 34px/1 var(--serif);padding-top:12px}
        .years i{width:132px;height:1px;background:currentColor;position:relative}
        .years i:before,.years i:after{content:'';position:absolute;width:7px;height:7px;top:-3px;transform:rotate(45deg);background:currentColor}
        .years i:after{right:0}
        .cover-plate{margin:15px auto 0;width:831px}
        .rule-end{position:absolute;bottom:25px;inset-inline:58px;padding-top:14px;border-top:1px solid var(--rule);font:550 20px/1.3 var(--serif);color:var(--green)}
        .rule-end div{font-size:18px}
        """)
        page.evaluate('document.fonts.ready')
        page.mouse.move(0, 0)
        raw = page.locator('#card').screenshot()
        image = Image.open(BytesIO(raw)).convert('RGB')
        image.resize((1200, 630), Image.Resampling.LANCZOS).save(ROOT/'assets/cover.png', optimize=True)
        browser.close()


if __name__ == '__main__':
    main()
