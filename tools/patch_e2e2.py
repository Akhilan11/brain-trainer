p = '/home/user/bp/test/e2e.mjs'
c = open(p).read()


def rep(a, b, n=1):
    global c
    assert c.count(a) == n, (a[:80], c.count(a))
    c = c.replace(a, b)


rep('''  if (prompt.includes("timed production-incident hiring simulation"))''', '''  if (prompt.includes("coaching a learner through debugging")) return { feedback: "You found the right metric. What changed just before it moved?", question: "Which deploy lines up with the drop?", ready: false };
  if (prompt.includes("teaching a learner how a production bug was fixed")) return { steps: [{ where: "retriever.py retrieve()", what: "Embed the query with the index's model.", why: "Vectors from different models can't be compared." }], pattern: "Keep both sides of a comparison on the same model." };
  if (prompt.includes("timed production-incident hiring simulation"))''')
rep('''      cmi.setCursor({ line: ln, ch: 4 });
    } else step("F12: textarea fallback (no CodeMirror in this mode)");''', '''      cmi.setCursor({ line: ln, ch: 4 });
    } else step("F12: textarea fallback (no CodeMirror in this mode)");
    await click('[data-act="coach"]'); await click('[data-coach="start"]');
    { const t = $('.coach-in[data-in="symptom"]'); t.value = "Users get wrong answers since the refresh; top-1 accuracy dropped."; t.dispatchEvent(new w.Event("input")); }
    if ($('[data-coach="check"]')) { await click('[data-coach="check"]', 200); step("coach feedback: " + (($(".coach-fb") || {}).textContent || "").slice(0, 70)); }
    await click('[data-coach="nudge"]'); step("coach nudge: " + (($(".coach-nudge") || {}).textContent || "").slice(0, 60));
    for (let i = 0; i < 6; i++) { await click('[data-coach="next"]', 80); await closeModal(); }
    step("coach steps open: " + $$(".coach-card").length + " | jumps " + $$(".coach-jump").length + " | diff lines " + $$("#coachreveal .da, #coachreveal .dr").length);
    await sleep(200); step("coach explanation: " + (($(".coach-explain") || {}).textContent || "(none)").slice(0, 80));
    { const j = $(".coach-jump"); if (j) { await click(j, 120); step("coach jump -> " + curFile()); } }''')
rep('''    const firstOwned = INC[id].owned[0]; await openFile(firstOwned);''', '''    const firstOwned = INC[id].owned[0]; await openFile(firstOwned);
    if (k === 1) { await click('[data-act="coach"]'); await click('[data-coach="start"]'); await click('[data-coach="next"]'); await click('[data-coach="next"]'); const m = $("[role=dialog]"); step("coach step 3 in a scored run asks first: " + !!m + " " + (m ? m.textContent.slice(0, 60) : "")); await closeModal(); await click('[data-act="closeside"]'); }''')
open(p, 'w').write(c)
print("ok")
