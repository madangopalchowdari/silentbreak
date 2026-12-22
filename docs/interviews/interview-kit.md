# Interview kit

Goal: learn whether silent changes after library upgrades cost real people real
time. We need five data or ML engineers, about 25 minutes each.

You are testing the idea, not selling it. Ask about what happened, not what they
might do. Don't describe the tool until the last five minutes.

## Who to talk to

They must have upgraded pandas, NumPy or scikit-learn in code that matters to
them within the last two years.

Aim for a mix: at least two who maintain production pipelines or models, at least
one from research or analytics, and no more than two close friends. Start with
people you know and ask each for one introduction. If you post in a community,
check its rules first.

## Message to send

> Hi [name], I'm looking into what goes wrong when people upgrade pandas, NumPy
> or scikit-learn. You've worked with these, so I'd love to hear how your last
> upgrade went, even if it was boring. Could you spare 25 minutes this week or
> next? I'm not selling anything, and I'll keep your name and company out of my
> notes.

If they don't reply, send this once after about five days:

> Hi [name], just checking whether you'd have 25 minutes to talk about library
> upgrades. No problem if not. Is there someone else you'd suggest?

## Before you start

Say: "I'll take notes without your name or company. Please don't share anything
confidential. You can skip any question. Is that OK?" Ask separately before
recording.

## Questions

**Their work (3 minutes)**

1. What do you build with pandas, NumPy or scikit-learn?
2. How do you decide when to upgrade them?

**The last upgrade (10 minutes)**

3. Tell me about the last time you upgraded one of them. What happened, step by step?
4. How did you check that everything still worked?
5. What took the most time?

**Changed results (7 minutes)**

6. Has a result ever changed after an upgrade without an error? What happened?
   - How did you notice, and how long did it take?
   - What did it affect?
   - How did you find the cause?
7. If never: how would you know if it had?
8. What have you tried to prevent this? What do you use today?

**The idea (5 minutes)**

9. Say: "I'm considering a command-line tool that lists the lines in your code
   whose results change between two versions, with an example that proves it."
   What would stop you using that?
10. Would you try a rough version on one of your own projects? Which one, and when?
11. Who else should I talk to?

## Mistakes to avoid

- Asking "Would you use this?" Most people say yes to be kind.
- Suggesting an answer, such as "That must have been painful?"
- Filling silences. Wait, and let them continue.
- Counting a crash or a removed function as a silent change.

## Notes template

Copy this to `docs/interviews/private/P1.md`. That folder is ignored by git.

```
ID: P1            Date:
Role and type of work (no name or company):
Libraries and versions:
Last upgrade, what happened:
How they checked it:
Silent change? yes / no / unsure
  What changed, how they noticed, time lost, what it affected:
What they use today:
What would stop them using the tool:
Agreed to try it? yes / no    Project and date:
Exact quotes:
Surprises:
```

## Scoring

Fixed before the first interview. Score each person the same day.

| Check | Counts as yes only if |
|---|---|
| A. Real problem | They describe a specific past upgrade that changed a result with no error |
| B. Real intent | They name a project and agree to try a rough version on it |

A person counts as "would use this" only if both A and B are yes. The gate needs
**3 of 5**. Report all five results, including the noes.
