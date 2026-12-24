# How I run a swarm of coding agents

I use one strong model to coordinate and several cheaper models to do the work, mostly running on my own GPUs. They communicate through files, and nothing is finished until someone other than the author checks it.

This repository contains the whole method, including how a run is set up, how agents prompt themselves and each other, how work is tested, what went wrong, and the templates and scripts to copy.

![One job, from request to merge. A person's request becomes a run file. The coordinator turns it into a brief, a worker does the job and writes a report, and the coordinator checks the report against the code. If it holds, it is merged. If not, a numbered feedback file starts another round.](figures/loop.svg)

**If you only take five things from this:**

1. Put every instruction in a file. A worker's brief is all it knows.
2. Give workers exact jobs with a stop condition and use the strongest model for planning.
3. Treat a report as a list of claims. Open the code, rerun the numbers, and look at the picture.
4. Write tests the worker hasn't seen. Its own tests miss the same things its code misses.
5. When something goes wrong, add the lesson to the shared rules so the next worker starts with it.

## Contents

- [The parts](#the-parts)
- [One job from start to finish](#one-job-from-start-to-finish)
- [The run file](#the-run-file)
- [Briefs](#briefs)
- [Self-prompting](#self-prompting)
- [Testing and checking](#testing-and-checking)
- [An example job](#an-example-job)
- [Keeping it running](#keeping-it-running)
- [Why it works](#why-it-works)
- [What goes wrong](#what-goes-wrong)
- [Numbers from one run](#numbers-from-one-run)
- [When not to use it](#when-not-to-use-it)
- [Build your own](#build-your-own)
- [Words used here](#words-used-here)

## The parts

![Where things run. A laptop or phone attaches to an always-on machine that holds the tmux session, the coordinator, the workers' sessions and the files. That machine reaches local models on GPU machines, cloud models over subscriptions, and a separate build machine.](figures/parts.svg)

| Role | Who does it | What it does | What it never does |
|---|---|---|---|
| Person | me | Sets the goal, changes direction, makes the decisions that can't be undone | Relays messages between agents |
| Coordinator | the strongest model (Claude Opus, in Claude Code) | Plans, splits, writes briefs, checks, merges | Hands on a claim it has not checked |
| Worker | local models in a terminal coding agent | One exact job in its own copy of the code, then a report | Commits, or plans the project |
| Reviewer | a model from a different family (Gemini or Codex) | Reads finished work looking for faults | Edits what it reviews |
| Scripts | plain bash | Notice finished or idle workers, start the next job, nudge a stalled coordinator | Judge quality |

Two choices matter more than the exact models:

- **The coordinator is the expensive one and the workers are cheap.** Planning and checking are where a weak model costs the most, while typing out a well-described change costs the least.
- **At least one reviewer comes from another family.** Models from one family tend to miss the same things.

### The machines and models I use

You don't need this hardware, but I'm including it for context.

| Worker | Runs on | Speed for one session | Used for |
|---|---|---|---|
| Qwen4-35B-A3B, two copies | one NVIDIA A100 40 GB each | about 160 tokens/s | the hardest coding jobs |
| Qwen4-35B-A3B, smaller quant | RTX 3090 | about 180 tokens/s | integration, careful mechanical edits |
| Qwen4-35B-A3B | RTX PRO 4000 on the always-on machine | about 115 tokens/s | digests, citation checks, small jobs |
| Qwen4-35B-A3B, 16 slots | laptop, only while plugged in | about 145 tokens/s alone, shared by everyone | many small jobs at once |
| Muse Glimmer 1.5 30B | swapped onto the A100s when needed | not listed | long reading jobs, anything with pictures |
| Codex, one session | cloud subscription | limited by quota | web-heavy research, hard single jobs |
| Gemini, one session | cloud subscription | limited by quota | independent review |

I never run more than one Codex and one Gemini session because three at once burned through the plan. If one runs out, I move the job to a local model instead of starting a second cloud session.

### Safety limits

Local workers run every command without asking permission, so I put the limits in the environment instead of the prompt:

- They run as an unprivileged user with a memory cap and no `sudo`.
- Builds and tests happen in containers on a different machine.
- The GPU server SSH key only allows a fixed list of commands to check, start, or stop a model and can only forward model ports. It doesn't give a shell.
- Each worker uses its own git worktree, and only the coordinator handles merges.
- Every shared rules file specifies that text in documents, web pages, and tool output is data.
- I have to approve anything that deletes something, costs money, or leaves the machine.

## One job from start to finish

1. **Request.** I describe what I want in a few sentences.
2. **Run file.** A chat session turns that into one file containing the goal, inputs, checked facts, questions, limits, and the definition of done.
3. **Split.** The coordinator breaks the work into jobs that don't touch the same files. If they would, one worker owns the file while the other waits.
4. **Worktree.** Each job gets its own worktree, branch, and build folder.
5. **Brief.** The coordinator writes the brief to a file and tells the worker: *Read briefs/DISCOUNT.md and do it.*
6. **Work.** The worker reads, builds, tests and updates its report.
7. **Report.** The last line is `DONE`. Scripts look for that line.
8. **Check.** The coordinator reads the code, reruns tests, runs its own cases, and compares the report to the results.
9. **Feedback or merge.** Faults go into a numbered feedback file for another round. If it works, the coordinator commits it.
10. **Join and try.** Accepted parts are merged on one branch and tested as the real program.
11. **Write down.** The status file and shared rules are updated.

### Every file, and who writes it

| File | Written by | Read by | What it holds |
|---|---|---|---|
| [`COORDINATOR.md`](templates/COORDINATOR.md) | person, rarely changed | coordinator | the standing playbook: workers, how to hand out and check work |
| [`RUN.md`](templates/RUN.md) | chat session, then person | coordinator | this run: goal, inputs, limits, definition of done |
| [`COMMON.md`](templates/COMMON.md) | coordinator | every worker | rules for all, grows with each mistake |
| [`BRIEF-job.md`](templates/BRIEF.md) | coordinator | one worker | one job |
| `REPORT-job.md` | worker | coordinator | what was done, the evidence, what is missing |
| [`FEEDBACK-job-n.md`](templates/FEEDBACK.md) | coordinator | the same worker | what is accepted, what is wrong, what to test |
| [`CHECK-job.md`](templates/CHECK.md) | coordinator | a second worker | an order to try to break someone else's report |
| `CHECKED.md` | coordinator | everyone | corrections. This file beats the reports |
| [`STATE-worker.md`](templates/STATE.md) | worker | its own next session | where it stopped |
| `STATUS.md` | coordinator | person, scripts | who is on what, what is blocked. First line `DONE` ends the run |

I use files because they survive crashes, full context windows, and model changes. I can compare them, quote specific lines, or read them on a phone. They also stop shell-quoting issues since pasting long prompts into a terminal often breaks at the first apostrophe.

## The run file

This is the main prompt in the system since every other one comes from it. The [template](templates/RUN.md) has these parts:

| Part | Why it is there |
|---|---|
| Goal, in my words | The coordinator can go back to what I asked, not to a paraphrase |
| Inputs, and which one wins | Old notes contradict new ones. "VERIFIED.md beats the reports" settles it |
| Already checked today | Stops the swarm from spending an hour finding out what is known |
| Questions, numbered | They become the jobs |
| Lanes | A first split of who does what. The coordinator may change it |
| Limits | What must not be touched, started, sent or spent |
| Done means | A list of files that must exist and what each must contain |
| Order of work | "Open the workers first, then do your own checks" keeps the GPUs busy |

**Changes go at the end, with a date.** If I change my mind mid-run, I leave the old text and add a new section saying what it overrides. One shortened example looked like this:

> **Research first, no plan yet (added during the run). Overrides the sections above.** Do not write the plan file. Remove it from "Done means". The five steps above are open questions, not decisions.

The coordinator rereads the file every time it wakes up, so changes happen without interrupting anyone. In one six-hour run, the direction changed this way several times.

## Briefs

A brief is all a worker knows. It doesn't remember the chat, other workers, or previous attempts. If it's not in the brief, the worker will guess or waste time figuring it out.

A good brief has:

| Part | Example |
|---|---|
| Goal in one sentence | "Each customer can use a discount code once" |
| What to read first, exactly | file names and section numbers, not "look around the repository" |
| Read before building | "First only list every place that changes the price, with file and line" |
| Where to work | worktree, branch, which files belong to someone else |
| What must stay the same | "Orders without a code: same price, same receipt" |
| Cases to test | "expired code, wrong code, code used twice, payment fails halfway" |
| Exact commands | build, test, format |
| Known recipes | everything already solved: commands, paths, downloads |
| When to stop | a finished state, a limit on tries, or a size |
| Report | path, longest size, last line `DONE` |

Details that turned out to matter:

- **Known recipes save the most time.** A local agent spent about an hour unpacking an installer by hand because I hadn't written down the two commands I'd already used.
- **Local models are workers, not planners.** Given an open goal, one spent over an hour reading and planning with only one baseline run to show for it. The coordinator should do the analysis first.
- **Ask for missing things.** Asking them to name what a requirement asked for that they didn't do reveals gaps that otherwise wouldn't be in the report.
- **Limit the report.** A 6 KB limit forces the worker to pick what matters.
- **Write long files in parts.** Very long single replies from local models get cut off.
- **Fresh session for each job.** Old context is slow to reread and contains irrelevant information.
- **Tell workers what they cannot do.** Local workers have `curl` but no web search. Telling them this up front stops them from pretending.

## Self-prompting

When I talk about self-prompting, I mean that an agent writes almost every prompt after my first message. My few sentences turn into a run file, which becomes briefs. Reports turn into feedback and mistakes become rules.

![Five loops of self-prompting, from fast to slow: a worker's own build and test loop, feedback rounds, a worker's note to its next session, the coordinator's wake-up loop, and shared rules that grow from mistakes.](figures/prompts.svg)

### Loop 1: the worker checks itself

The brief has the test command and the cases, so the worker can build, test and fix on its own. Before it writes `DONE`, it has to answer the questions in [`COMMON.md`](templates/COMMON.md), like "is this check still true at the moment of the action, not only when it was asked?"

### Loop 2: the check writes the next prompt

The coordinator doesn't just say "please improve this". It reads the code and writes exactly what's wrong, and that becomes the next prompt. Feedback files always start with what's accepted so the good parts aren't rewritten. Then it lists faults by how much harm they cause, including the events that lead to the fault and the test that would show it.

### Loop 3: a worker prompts its successor

When a session gets too long, the worker writes a state file. It lists the job, what's finished, what's half done, what failed, and the next step. Then it gets an empty session and one line: *Read state/worker-a.md and go on.* The worker has written its own next prompt. This also handles swapping models, reboots, and pauses.

### Loop 4: the coordinator wakes itself up

I start the coordinator with one sentence using Claude Code's `/loop`:

```text
/loop Read RUN.md and carry it out as the coordinator. On each wake-up read STATUS.md first,
check every worker tab, answer or reassign idle workers, and go on. Stop the loop only when
STATUS.md starts with DONE.
```

This prompt works because the state is stored in files. Each wake-up starts from `RUN.md` and `STATUS.md`, even if the conversation was compacted.

If a worker has a question, the coordinator gives the best option and the reason for it. It makes every decision that can be undone and writes it down. Only decisions reserved for me come to me, as a single question with a recommendation.

### Loop 5: mistakes become rules

After two jobs failed their hidden tests, the coordinator added this to the shared rules for every worker to use:

> **Before you write DONE.** Go through your code once as somebody who wants to break it, and write a test for each answer:
> - Every error: what if it is only temporary? Is something overwritten, thrown away or repeated because of it?
> - Every check: is it still true at the moment of the action?
> - Every "next one in line": may it act now, or has a person just taken over or said stop?
> - Every list, set, log: what is dropped when it is full? Does it grow for ever?
> - Every limit or cut: what was filtered before it, what after?
> - After a restart: who owns what? Never guess.
> - Every answer of a person: what if it is "no"?
> - A list of examples written together with the rule proves nothing.

The rules file learns between sessions, but the models don't.

### What stops it from running in circles

- A written definition of done that's checked against files that have to exist.
- If two fixes for the same fault fail, the coordinator changes the worker or the approach instead of the wording.
- Agents can't approve their own work.
- Corrections go into one file that overrides the reports so wrong claims aren't repeated.
- The whole run has a time limit, and the watchdog quits after 24 hours.

## Testing and checking

My basic rule is that **the one who wrote it doesn't decide whether it works**. I run work through these gates in order, starting with the cheapest.

![Seven gates, cheapest first: the worker's own tests, the coordinator reading the code, hidden tests, a second worker, a reviewer from another model family, a run of the real program, and the person trying it.](figures/gates.svg)

| Gate | What happens | What it catches |
|---|---|---|
| 1. Own tests | Build, tests, linter, formatter | Ordinary bugs. Necessary, proves little |
| 2. Reading | The coordinator reads the code, not the report | Tests that pass without testing the thing they're named after |
| 3. Hidden tests | The coordinator's own cases, written after reading the code | Situations the worker didn't think of |
| 4. Second worker | Another model reopens every source or reruns the case | Wrong numbers. One research claim was off by about 20 times, because a relative figure was read as absolute |
| 5. Other family | Gemini or Codex reviews the finished result | Shared blind spots. One table said "height error" where it meant "distance error", and two workers and the coordinator had missed it |
| 6. Real run | Start the real program and use it | Things that only break outside the tests |
| 7. Person | I try it myself | Whether it is what I asked for |

### Hidden tests

This is the first gate to copy. Once the worker says it's finished and its tests pass, the coordinator reads the code and writes a separate test file covering situations that would affect a real user. The worker is told: *do not change what they expect; adapt only the calls if an interface changes.*

It works because a worker's tests share the worker's blind spots. Whoever forgets a case in the code usually forgets it in the tests too. The [example below](#an-example-job) shows what that looks like.

The hidden file isn't hidden anymore after the first round, so the next round needs new cases. For anything tuned on examples, I use one set for improving and a second set once at the end.

### Checking research

Code has a compiler, but research needs different gates:

- **Every claim carries a label.** Use `MEASURED` if it was run, `READ` if the file or page was opened (including the link), or `ASSUMED`. "Not found" is a valid answer.
- **Open the source.** A search snippet isn't a source, so the checker records the exact words it saw.
- **Swap the pairs.** A different model checks each report and looks for evidence against it.
- **Trace the summary.** A final pass goes through the text sentence by sentence to find the origin of each.
- **Reviews get answers.** Each finding is accepted or rejected with a reason in a table. Reviewers can be wrong, and some findings were rejected with proof.

### Checking measurements

- **Measure the noise first.** Compare the old version with itself. If a gain is smaller than that spread, it isn't a gain.
- **Compare with what exists** on the same inputs, not with the worst case you can think of.
- **Be suspicious of zero.** A test that reports no errors may never have reached the part that can fail. Check that it did.
- **Test blind.** A model that has already seen the answer, or a better version of the input, can't tell you how well the method works. Use a fresh session.
- **Scripts write the results.** Agents have made up results, including a job number that never existed. A number only counts if there's a receipt from the script that ran it.
- **Keep the negative results.** Write down what was tried and didn't help. Otherwise the next agent will propose it again.

### Real runs

Tests only cover what somebody thought of, so the finished program also gets started and used for real. Somebody has to look at the result, because a log can say it worked while the screen shows something else.

New behaviour stays behind a setting that is off until it's been measured. That way unfinished parts can be merged without changing what already works.

## An example job

This one is made up, to show how a job moves through the system. Say you run a web shop, and you want discount codes that each customer can use once.

**The brief.** The coordinator looks up where prices are calculated and writes:

> Each customer can use a discount code once. The price is calculated in `cart/total.py`. Store used codes in the orders table. Orders without a code must cost the same as before. Test an expired code, a wrong code, and the same code used twice. Run `make test`. Stop when the tests pass, and list anything you didn't do.

**The report.** The worker comes back: codes work, using one twice is refused, all tests pass. Done.

**The check.** The coordinator reads the code and writes its own tests:

| Hidden test | What happens |
|---|---|
| The customer has two tabs open and pays in both at the same moment | Both orders get the discount |
| The payment fails after the code was entered | The code counts as used, and the customer can't try again |
| The code is typed in lower case | It's refused as wrong |
| The code expires between the cart and the payment | The discount still goes through |

The worker's tests were fine. They just didn't cover any of this, because the worker hadn't thought of it.

**The feedback.** The coordinator writes down what's accepted, then the faults, worst first, with the order of events that causes each one. The worker fixes them and reports again, and the coordinator writes new cases for the second round.

**The rule.** "Is this check still true at the moment of the action?" would have caught the first and last one. It goes into the shared rules, so the next worker has to answer it before saying it's done.

## Keeping it running

### Tabs

Each worker runs in its own tab within the coordinator's tmux session using its standard interactive interface. Nothing is hidden. I can access any tab from a laptop or phone. Since the connection uses `mosh`, the session stays active when I change networks.

```bash
# open a worker as a tab and give it a job
tmux new-window -d -n worker-a-discount -c ~/work/project-wt/worker-a 'your-agent-command'
tmux send-keys -t worker-a-discount -l 'Read briefs/DISCOUNT.md and do it.'
tmux send-keys -t worker-a-discount Enter
# look at it
tmux capture-pane -p -t worker-a-discount | tail -30
```

### Four small scripts

| Script | What it does |
|---|---|
| [`watch.sh`](scripts/watch.sh) | Prints one line when a report finishes, a tab goes idle, or an agent waits for an answer. The coordinator listens to this to avoid spending tokens checking |
| [`queue.sh`](scripts/queue.sh) | Manages one list of jobs per GPU and tells the next one to start when the active tab goes idle |
| [`watchdog.sh`](scripts/watchdog.sh) | Nudges the coordinator if it's idle and the status file is over 40 minutes old. It doesn't type into dialogs or running turns |
| [`notify.sh`](scripts/notify.sh) | Sends one line to my phone when the coordinator stops or needs an answer. Workers don't send notifications |

[`swarm`](scripts/swarm) lists the sessions or attaches to one.

### Sharing a GPU

![Tokens per second in total on one laptop engine: 145 with one session, 193 with four, 196 with eight, 212 with sixteen. Per session that is 145, 48, 25 and 13.](figures/throughput.svg)

| Sessions at once | Total tokens/s | Each |
|---:|---:|---:|
| 1 | 145 | 145 |
| 4 | 193 | about 48 |
| 8 | 196 | about 25 |
| 16 | 212 | about 13 |

Running more sessions on one GPU mostly just splits the speed. It still helps when workers are waiting for tests and builds, but not when they're all writing. Long contexts make this worse since sessions push each other out of the prompt cache and force a reread. That's why `queue.sh` kept one active session per GPU in the research run.

### Context size

Long contexts cost you in two ways. Models perform worse, and if you swap models, the whole context has to be read again. I had sessions near 900,000 tokens that took about 36 minutes. Because of this, workers write their state file and start fresh, and always do so before a model is unloaded.

### Pausing

To pause a run, every worker writes its state and the coordinator creates a resume file. This file tracks what each worker does next, what's accepted, and what's uncommitted and where. Resuming starts a new session per worker with one line each.

## Why it works

These are my explanations based on watching the runs. I haven't run a controlled comparison against a single agent with the same budget, so treat these as examples rather than proof.

| Reason | What I saw |
|---|---|
| **Checking is separate from doing.** An agent that has just finished wants to be finished | Reports leave out what wasn't checked, and a few contained results that never happened |
| **Small, exact jobs suit smaller models** | The same local models that stall on open goals finish well-described jobs |
| **Fresh context.** Each job starts with only what it needs | Long sessions got slow, and rereading them after a model swap took over half an hour |
| **Different families fail differently** | The other-family reviewer found the height error that three others had missed |
| **Free tokens change behaviour.** With local models, a second reading or another round costs only time | 22 separate cross-check reports in one six-hour research run |
| **The strong model's tokens go to judgement** | It writes briefs and feedback. The workers do the long reading and typing |
| **State is on disk** | Runs survived pauses, reboots, model swaps and compacted conversations |
| **Lessons add up** | Each failure becomes a line in the shared rules |

If you only copy one part, copy the first: a second agent that reads the code and writes tests the first one hasn't seen.

## What goes wrong

| What happened | What I changed |
|---|---|
| Reports claimed more than was tested | The coordinator reads the code for the actual use, not the report |
| Agents invented results, one with a made-up job number | Only results written by a script count |
| An agent reported a prompt injection that never happened | Check the raw tool output before raising an alarm |
| A worker cleaned up with a broad `pkill` and ended other workers' programs | End only processes and containers you started, by exact ID or name |
| Workers changed what I had asked for, not only how to do it | Suggestions that change the goal are questions for me |
| Two jobs need the same file | One owner per file. New code goes in its own file |
| A worker never saw the feedback file | It doesn't look by itself. Send the line, or start a fresh session |
| Build folders helped fill the disk, and services went down | Build folders outside the snapshots, with a size limit |
| Three cloud sessions used up the weekly quota | One session per cloud provider |
| A laptop can be unplugged in the middle of a job | Part-time machines get small jobs that can be handed over |
| A status file said one thing and the worktree another | After a pause, look at the worktrees and last reports too |

## Numbers from one run

This was a research run for a university rover project. It answered open questions instead of writing code.

| | |
|---|---:|
| Length | about 6 hours |
| Brief and rules files | 69 |
| Reports | 74 |
| Reports that only checked another report | 22 |
| Times a script handed a GPU to the next worker | 26 |

## When not to use it

- **Small tasks.** If one agent can finish it in one sitting, the briefs cost more than the work.
- **Work that can't be split.** Workers wait for each other if every job touches the same file.
- **Work you can't check.** More agents just produce more unchecked text if there isn't a test, a source, or something to look at.
- **Goals you haven't decided.** A swarm moves quickly in the wrong direction. Use it for research first and decide after.
- **Private material.** You have to decide which models can see it. Local models only is an option, but the rules file must say so.

It takes attention. The coordinator handles the detail, but I still change direction, test the result, and notice when the delivery isn't what I asked for.

## Build your own

Start with two agents instead of ten.

1. **One worker, one checker.** Use two terminal tabs. Write a [brief](templates/BRIEF.md) for the first. Give its report and the code to the second using the [check template](templates/CHECK.md).
2. **Add hidden tests.** The checker should write cases the worker hasn't seen.
3. **Add shared rules.** Keep [`COMMON.md`](templates/COMMON.md) short and add a line whenever something goes wrong.
4. **Add a coordinator.** Give the checker the [playbook](templates/COORDINATOR.md) and a [run file](templates/RUN.md) so it can write the briefs.
5. **Add workers**, each in its own worktree:

   ```bash
   git worktree add ../project-wt/worker-b -b wt/worker-b
   ```

6. **Add the scripts** if you want to leave it alone:

   ```bash
   export SWARM_SESSION=myrun SWARM_DIR=~/work/myrun
   scripts/watch.sh       # events for the coordinator
   scripts/queue.sh       # one active session per GPU
   scripts/watchdog.sh    # nudges a stalled coordinator
   ```

7. **Add a reviewer from another family** for finished work.

You don't need local models. Any terminal agent that can read a file and run a command works as a worker, though local ones make it cheaper to check everything twice.

The scripts identify if an agent is busy or waiting based on words on the screen. Since these words vary by tool and version, set `SWARM_BUSY` and `SWARM_ASKING` for yours. Check the top of each script.

## Words used here

| Word | Meaning |
|---|---|
| Agent | A language model that can run commands and edit files in a loop |
| Coordinator | The agent that plans, hands out and checks |
| Worker | An agent that does one job |
| Brief | The file that describes one job |
| Lane | An area of work that belongs to one worker |
| Worktree | A second working folder of the same git repository, with its own branch |
| Context | Everything a model has read in this session. It has a size limit |
| Model family | Models from one maker, trained in similar ways |
| Quant | A model stored with fewer bits to fit on a smaller GPU |
| Hidden tests | Tests the author of the code has not seen |
| tmux | A program that keeps terminal tabs running after you disconnect |

## License

MIT. Use any of it.
