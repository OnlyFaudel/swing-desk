"""The fact-check house rule (factcheck.py, Dec 2 2026): every claim in Faudel's post is checked against official sources
before the team answers (event dates against the official calendar and price moves against our prices by code, the rest
by the Questioner with a source or "unverified"); a wrong claim is corrected first; going along with an unchecked claim is
a miss; the Saturday report counts how often he was corrected."""
import os, sys, json, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import pandas as pd
import factcheck as F
import failures

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


d0 = tempfile.mkdtemp()
F.LOG, F.HISTORY = os.path.join(d0, "checks.json"), os.path.join(d0, "history.json")
failures.PATH = os.path.join(d0, "failures.json")
today = dt.date(2026, 12, 2)  # a Wednesday

check(F.when_in("you guys are taking into account the gdp tmr right?", today) == ("tomorrow", [dt.date(2026, 12, 3)]), "'tmr' is tomorrow")
check(F.when_in("is the jobs report friday", today)[1] == [dt.date(2026, 12, 4)], "'friday' is this Friday")
check(F.when_in("CPI on dec 10?", today)[1] == [dt.date(2026, 12, 10)], "'dec 10' is a date")
check(F.when_in("anything big next week", today)[1][0] == dt.date(2026, 12, 7), "'next week' starts Monday")
check(F.when_in("my friend said uranium is hot", today) == (None, []), "no time words: no date claim")

CAL = [{"kind": "gdp", "stage": "third", "title": "GDP, third estimate for Q3 2026 (BEA)", "when": "2026-12-23T08:30",
        "source": "https://www.bea.gov/news/schedule/ics/online-calendar-subscription.ics"},
       {"kind": "jobs", "title": "Jobs report (BLS Employment Situation)", "when": "2026-12-04T08:30", "source": "FRED release calendar (BLS dates)"}]
c = F.event_claims("you guys are taking into account the gdp tmr right?", today, CAL, ["gdp"])
check(len(c) == 1 and c[0]["verdict"] == "wrong" and "Dec 23 at 8:30 AM ET" in c[0]["truth"] and c[0]["source"] == "BEA's release calendar"
      and c[0]["url"] == "https://www.bea.gov/news/schedule", f"'the gdp tmr': wrong, with BEA's real date ({c[0]['truth'] if c else ''})")
c2 = F.event_claims("jobs report friday, right?", today, CAL, ["jobs"])
check(c2 and c2[0]["verdict"] == "right" and "Fri Dec 4 at 8:30 AM ET" in c2[0]["truth"], "'jobs report friday': right, with the time")
check(F.event_claims("how does gdp affect us", today, CAL, ["gdp"]) == [], "no date in the post: nothing to check about the date")

idx = pd.to_datetime(["2026-11-30", "2026-12-01", "2026-12-02"])
data = {"CCJ": pd.DataFrame({"Close": [60.0, 61.0, 59.78]}, index=idx), "UUUU": pd.DataFrame({"Close": [5.0, 5.0, 5.48]}, index=idx)}
p = F.price_claims("CCJ is down 8% today and UUUU jumped 10%", data, {}, False, today)
check([x["verdict"] for x in p] == ["wrong", "right"] and "CCJ -2.0%" in p[0]["truth"], f"price moves checked on our prices ({[x['truth'] for x in p]})")
check(F.price_claims("should we sell if UUUU is down 10%?", data, {}, False, today) == [], "a plan ('sell if it's down 10%') isn't a claim")


class Desk:
    available = True

    def ask(self, role, tier, prompt, ctx, **k):
        assert role == "questioner" and "CHECKED_BY_CODE" in ctx and "official" in prompt
        return {"claims": [{"claim": "Cameco raised its 2026 guidance", "verdict": "wrong", "truth": "Cameco narrowed it on Oct 30",
                            "source": "Cameco Q3 2026 release", "url": "https://www.cameco.com/"},
                           {"claim": "Kazatomprom cut output", "verdict": "right", "truth": "", "source": ""},
                           {"claim": "A GDP release comes out tomorrow", "verdict": "right", "source": "x"}]}


cl = F.check("the gdp tmr, and Cameco raised guidance and Kazatomprom cut output", today, CAL, ["gdp"], desk=Desk())
check([(x["n"], x["verdict"], x["by"]) for x in cl] == [(1, "wrong", "code"), (2, "wrong", "questioner"), (3, "unverified", "questioner")],
      f"code first, then the Questioner; no source means unverified; the date it repeats isn't counted twice ({[(x['n'], x['verdict'], x['by']) for x in cl]})")
tt = F.thread_text(cl)
check(tt.startswith("Fact check before anyone answers") and "1. You said: A GDP release comes out tomorrow (Thu Dec 3). That's not right" in tt
      and "couldn't verify it from an official source" in tt, "the thread opens with the check, plainly")
r = F.team_rules(cl)
check(len(r["FACT_CHECK"]) == 3 and "never treat a claim" in r["FACT_RULE"], "every teammate sees the check and the rule")

text, m = F.enforce(cl, {"say": "We're watching GDP tomorrow.", "builds_on": [1]}, {"risk": {"builds_on": [1]}, "macro": {"builds_on": []}})
check(text.startswith("Correction first: you said a GDP release comes out tomorrow") and "We're watching GDP tomorrow." in text,
      "an answer that leaves the wrong claim out gets the correction first")
check(sorted(x["who"] for x in m) == ["pm", "pm", "risk"] and not any(x["who"] == "macro" for x in m),
      f"misses: the PM didn't correct and answered as if true; Risk built on it; Macro didn't ({[x['what'] for x in m]})")
text2, m2 = F.enforce(cl, {"say": "No GDP tomorrow: BEA's next is Dec 23. Cameco narrowed guidance.", "corrected": [1, 2]}, {})
check(text2.startswith("No GDP tomorrow") and m2 == [], "an answer that corrects him itself: kept as written, no miss")
text3, m3 = F.enforce(cl, None, {})
check(text3.startswith("Correction first") and m3 == [], "agents off: the code's correction is the answer")

json.dump({"items": [{"day": "2026-12-02", "post": "gdp tmr", "claims": [{"n": 1, "claim": "GDP tomorrow", "verdict": "wrong"}],
                      "corrected": [], "went_along": True, "misses": [{"who": "pm", "what": "x"}, {"who": "risk", "what": "y"}]}]}, open(F.HISTORY, "w"))
F.log("the gdp tmr...", cl, m, today)
fl = json.load(open(failures.PATH))
check(sum(1 for x in fl["items"] if x["kind"] == "agreed_unchecked") == 3, "each miss is in the failure log as agreed_unchecked")
s = F.stats()
check(s["posts"] == 2 and s["claims"] == 4 and s["wrong"] == 3 and s["corrected"] == 2 and s["misses"] == 5, f"the record ({s})")
ln = F.lines(dt.date(2026, 12, 5))
print("\n".join(ln))
check(ln[0].startswith("This week: 4 of your claims checked in 2 posts") and "corrected you 2 of 3 times (67%)" in ln[0]
      and "Portfolio Manager 3" in ln[0], "the Saturday report says how often he was corrected and who went along")

print("t52 OK" if ok else "t52 FAILED")
sys.exit(0 if ok else 1)
