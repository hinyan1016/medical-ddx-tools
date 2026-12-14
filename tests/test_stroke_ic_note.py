"""脳梗塞IC記録ツールの操作、条件分岐、入力消去と表示幅を検査する。"""
from pathlib import Path

from playwright.sync_api import sync_playwright


URL = (Path(__file__).resolve().parents[1] / "stroke_ic_note.html").as_uri()


def test_stroke_ic_note():
    errors, requests = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1366, "height": 900})
        page.set_default_timeout(4000)
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("request", lambda req: requests.append(req.url) if req.url.startswith("http") else None)
        page.goto(URL + "?selftest")
        assert page.evaluate("window.__selftest.pass")
        page.goto(URL)
        loc = page.locator
        copy = loc("#btn-copy")

        def text():
            return loc("#note").input_value()

        def tab(index):
            loc("#sections button").nth(index).click()

        def choose(name, value):
            loc(f'#{name} input[value="{value}"]').click()

        def reset(accept=True):
            page.once("dialog", lambda dialog: dialog.accept() if accept else dialog.dismiss())
            loc("#btn-reset").click()

        # 全診断と2つの再灌流療法を組み合わせ、選んだ状態だけが転記されるか調べる。
        combinations = page.evaluate("""() => {
      let n=0;
      const q = id => document.getElementById(id);
      for(const t of q('type').querySelectorAll('input')) {
        t.click();
        for(const l of q('tpa').querySelectorAll('input')) {
          l.click();
          for(const r of q('evt').querySelectorAll('input')) {
            r.click();
            let value=q('note').value;
            if(!value.includes('静注血栓溶解療法（rt-PA）：'+l.nextElementSibling.textContent)
              || !value.includes('機械的血栓回収療法：'+r.nextElementSibling.textContent)
              || /undefined|null|再発予防|説明相手|DNAR|理解と質問/.test(value)) throw Error(value);
            n++;
          }
        }
      }
      return n;
    }""")
        assert combinations == 360
        page.goto(URL)
        assert not text() and copy.is_disabled()
        for stage in ["初回説明", "経過報告", "病状変化", "退院・転院"]:
            choose("stage", stage)
            assert stage in text() and copy.is_disabled()
        loc("#stageDetail3").fill("移乗は見守り")
        choose("stage", "初回説明")
        assert "移乗は見守り" not in text()
        choose("stage", "退院・転院")
        assert "移乗は見守り" in text()
        choose("method", "電話")
        choose("family", "子")
        assert "説明相手：子" in text() and "本人" not in text()
        loc("#next").click()
        choose("type", "athero")
        choose("confidence", "確定")
        loc("#mechanism input").check()
        loc("#side").select_option("左")
        loc("#vesselSide").select_option("右")
        loc("#atheroVessel").select_option("頸部内頸動脈")
        choose("atheroLesion", "狭窄")
        choose("atheroMech", "血栓性")
        assert "右頸部内頸動脈" in text() and "一般的な機序" in text()
        choose("atheroMech", "動脈原性塞栓（artery to artery）")
        assert text().count("その先の血管を詰まらせた") == 1
        choose("type", "dissection")
        for phrase in ["頸部内頸動脈", "確定", "一般的な機序", "推定機序"]:
            assert phrase not in text()
        choose("type", "athero")
        assert "右頸部内頸動脈" in text()
        loc("#atheroVessel").select_option("脳底動脈")
        assert "右脳底動脈" not in text()
        choose("type", "ce")
        choose("ceSource", "心房細動（今回判明）")
        assert "心房細動" in text() and "抗凝固薬" not in text()
        choose("type", "tia")
        choose("confidence", "疑い")
        loc("#lastWell").fill("前夜22時")
        loc("#found").fill("起床時6時")
        assert "心房細動" not in text() and "一過性脳虚血発作（TIA）の疑い" in text()
        assert "最終健常確認：前夜22時" in text() and "発症：" not in text()
        for score in ["-1", "43", "1.5", "1e1"]:
            loc("#nihss").fill(score)
            assert copy.is_disabled() and "来院時NIHSS" not in text()
        loc("#nihss").fill("0")
        loc("#nowScore").fill("42")
        assert "来院時NIHSS：0点" in text() and "説明時NIHSS：42点" in text()
        assert copy.is_enabled()
        reset(False)
        assert "前夜22時" in text()
        reset()
        assert not text() and copy.is_disabled()
        tab(1)
        choose("type", "athero")
        assert "確定" not in text() and "関連血管" not in text()
        choose("type", "bad")
        choose("symptom", "嚥下障害")
        tab(2)
        choose("tpa", "done")
        choose("evt", "outside")
        loc("#reperfNote").fill("主幹動脈閉塞なし")
        choose("test", "経食道心エコー")
        assert "静注血栓溶解療法（rt-PA）：実施済み" in text()
        assert "機械的血栓回収療法：適応外" in text()
        assert "出血性梗塞" not in text()
        tab(3)
        assert loc('#course .related input[value="誤嚥性肺炎"]').count() == 1
        choose("course", "誤嚥性肺炎")
        choose("course", "発症早期の症状悪化")
        assert "麻痺が進む" not in text()
        choose("course", "治療中も発症早期に麻痺が進む可能性")
        assert "麻痺が進むことがある" in text()
        choose("preventExtra", "fast")
        assert "救急車" in text() and "顔のゆがみ" not in text()
        choose("preventExtra", "signs")
        assert "顔のゆがみ" in text()
        assert text().count("誤嚥性肺炎") == 1
        choose("drug", "hold")
        tab(1)
        choose("type", "undetermined")
        assert "一時保留" in text() and "ホルター" not in text()
        tab(4)
        choose("decision", "判断を保留")
        assert copy.is_disabled()
        loc("#decisionNote").fill("経管栄養について")
        choose("code", "dnar")
        assert copy.is_disabled()
        loc("#codeNote").fill("家族と確認")
        loc("#qa").fill("質問\n回答〜補足\n<b>テスト</b>")
        assert "心停止時" in text() and copy.is_enabled()
        loc("#compact").click()
        for phrase in ["経管栄養について", "判断を保留", "質問\n回答-補足", "主幹動脈閉塞なし", "一時保留"]:
            assert phrase in text()
        assert not loc("#output b:text('テスト')").count()
        page.evaluate("""Object.defineProperty(navigator,'clipboard',{
            value:{writeText:async value=>{window.copied=value}}, configurable:true})""")
        copy.click()
        assert page.evaluate("window.copied") == text()
        page.evaluate("""Object.defineProperty(navigator,'clipboard',{value:null});
            document.execCommand=()=>false""")
        copy.click()
        assert "手動" in loc("#copyMsg").inner_text()
        assert loc("#note").evaluate("e=>e.selectionEnd-e.selectionStart") == len(text())
        for width in (320, 390, 768, 851, 1024, 1366):
            page.set_viewport_size({"width": width, "height": 780})
            for i in range(5):
                tab(i)
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (width, i)
            if width <= 850:
                loc("#review").click()
                assert copy.is_visible() and "判断を保留" in text()
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                loc("#return").click()
                assert loc("#qa").is_visible()
        reset()
        assert not text() and copy.is_disabled()
        assert not errors and not requests, (errors, requests)
        browser.close()


if __name__ == "__main__":
    test_stroke_ic_note()
    print("stroke_ic_note PASS")
