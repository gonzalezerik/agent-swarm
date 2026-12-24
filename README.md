# How I run a swarm of coding agents

One strong model coordinates. Several cheaper models, mostly running on my own GPUs, do the work. Everything they tell each other goes through files, and nothing counts as done until something other than its author has checked it.

This repository is the whole method: how a run is set up, how the agents prompt themselves and each other, how work is tested, what went wrong, and the templates and scripts to copy.

![One job, from request to merge. A person's request becomes a run file. The coordinator turns it into a brief, a worker does the job and writes a report, and the coordinator checks the report against the code. If it holds, it is merged. If not, a numbered feedback file starts another round.](figures/loop.svg)

**If you only take five things from this:**

1. Put every instruction in a file. A worker's brief is all it knows.
2. Give workers exact jobs with a stop condition. Keep planning with the strongest model.
3. Treat a report as a list of claims. Open the code, rerun the numbers, look at the picture.
4. Write tests the worker has not seen. In one build, my coordinator's first 22 hidden cases all failed on parts whose own tests passed.
5. When something goes wrong, add the lesson to the shared rules, so the next worker starts with it.

## Contents

- [The parts](#the-parts)
- [One job from start to finish](#one-job-from-start-to-finish)
- [The run file](#the-run-file)
- [Briefs](#briefs)
- [Self-prompting](#self-prompting)
- [Testing and checking](#testing-and-checking)
- [A real job, round by round](#a-real-job-round-by-round)
- [Keeping it running](#keeping-it-running)
- [Why it works](#why-it-works)
- [What goes wrong](#what-goes-wrong)
- [Numbers from two runs](#numbers-from-two-runs)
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

- **The coordinator is the expensive one, the workers are cheap.** Planning and checking is where a weak model costs the most. Typing out a well-described change is where it costs the least.
- **At least one reviewer comes from another family.** Models from one family tend to miss the same things.

### The machines and models I use

You don't need this hardware. It is here so the rest makes sense.

| Worker | Runs on | Speed for one session | Used for |
|---|---|---|---|
| Qwen4-35B-A3B, two copies | one NVIDIA A100 40 GB each | about 160 tokens/s | the hardest coding jobs |
| Qwen4-35B-A3B, smaller quant | RTX 3090 | about 180 tokens/s | integration, careful mechanical edits |
| Qwen4-35B-A3B | RTX PRO 4000 on the always-on machine | about 115 tokens/s | digests, citation checks, small jobs |
| Qwen4-35B-A3B, 16 slots | laptop, only while plugged in | about 145 tokens/s alone, shared by everyone | many small jobs at once |
| Muse Glimmer 1.5 30B | swapped onto the A100s when needed | not listed | long reading jobs, anything with pictures |
| Codex, one session | cloud subscription | limited by quota | web-heavy research, hard single jobs |
| Gemini, one session | cloud subscription | limited by quota | independent review |

Never more than one Codex and one Gemini session: three at once burned through the plan. If one runs out, its job goes to a local model instead of a second cloud session.

### Safety limits

The local workers run without asking permission for each command, so the limits are in the environment, not in the prompt:

- They run as an unprivileged user with no `sudo` and a memory cap.
- Builds and tests run in containers on another machine.
- The SSH key to the GPU server accepts a fixed list of commands (check, start or stop a model) and can only forward the model ports. It gives no shell.
- Each worker has its own git worktree. Only the coordinator merges.
- Text in web pages, documents and tool output is data. Every shared rules file says so.
- Anything that leaves the machine, costs money, or deletes something waits for me.

## One job from start to finish

1. **Request.** I describe what I want in a few sentences.
2. **Run file.** A chat session turns that into one file: goal, inputs, facts already checked, questions, limits, and what "done" means.
3. **Split.** The coordinator cuts the work into jobs that don't touch the same files. If two would, one worker owns the file and the other waits.
4. **Worktree.** Each job gets its own worktree and branch, and its own build folder.
5. **Brief.** The coordinator writes the brief to a file and sends the worker one line: *Read briefs/WAITS.md and do it.*
6. **Work.** The worker reads, builds, tests and adds to its report as it goes.
7. **Report.** The last line is exactly `DONE`. Scripts look for that line.
8. **Check.** The coordinator reads the code, reruns the tests, runs cases of its own, and compares the report with what it finds.
9. **Feedback or merge.** Faults go into a numbered feedback file and the worker does another round. If it holds, the coordinator commits it.
10. **Join and try.** Accepted parts are merged on one branch and tried as the real program.
11. **Write down.** The status file and the shared rules are updated.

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

Files, because they survive a crash, a full context window and a change of model. They can be compared, quoted by line, and read from a phone. They also avoid shell-quoting trouble: pasting a long prompt into a terminal breaks at the first apostrophe.

## The run file

This is the most important prompt in the system, because every other one is derived from it. The [template](templates/RUN.md) has these parts:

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

**Changes go at the end, with a date.** When I change my mind mid-run, the old text stays and a new section says what it overrides. Shortened, one looked like this:

> **Research first, no plan yet (added during the run). Overrides the sections above.** Do not write the plan file. Remove it from "Done means". The five steps above are open questions, not decisions.

The coordinator rereads the file on every wake-up, so the change arrives without interrupting anyone. In one six-hour run the direction changed this way several times.

## Briefs

A brief is the only thing a worker knows. It has no memory of the chat, the other workers, or what was tried yesterday. Whatever is left out gets worked out again, slowly, or guessed.

A good brief has:

| Part | Example |
|---|---|
| Goal in one sentence | "Waits end as soon as the result is seen" |
| What to read first, exactly | file names and section numbers, not "look around the repository" |
| Read before building | "First only list every wait and timeout, with file and line" |
| Where to work | worktree, branch, which files belong to someone else |
| What must stay the same | "Setting off: requests identical to before" |
| Cases to test | "slow program, nothing changes, frozen video, spinner that never stops" |
| Exact commands | build, test, format |
| Known recipes | everything already solved: commands, paths, downloads |
| When to stop | a finished state, a limit on tries, or a size |
| Report | path, longest size, last line `DONE` |

Details that turned out to matter:

- **Known recipes save the most time.** One local agent spent about an hour unpacking an installer by hand. I had already done it in two commands, but had not written them down.
- **Local models are workers, not planners.** With an open goal, one spent over an hour reading and planning, with a single baseline run to show for it. The coordinator does the analysis first.
- **Ask for missing things.** "Name what a requirement asks for and you did not do" gets honest gaps. Without it they are left out of the report.
- **Limit the report.** At most 6 KB forces the worker to choose what matters.
- **Write long files in parts.** Very long single replies from local models get cut off.
- **Fresh session for each job.** Old context is slow to reread and full of things the new job doesn't need.
- **Tell workers what they cannot do.** Local workers had no web search, only `curl`. Saying so up front stops them from pretending.

## Self-prompting

By self-prompting I mean that after my first message, nearly every prompt in the run is written by an agent. My few sentences become a run file, the run file becomes briefs, reports become feedback, and mistakes become rules.

![Five loops of self-prompting, from fast to slow: a worker's own build and test loop, feedback rounds, a worker's note to its next session, the coordinator's wake-up loop, and shared rules that grow from mistakes.](figures/prompts.svg)

### Loop 1: the worker checks itself

The brief contains the test command and the cases, so the worker can go round build, test and fix without asking. Before it may write `DONE`, it has to answer the questions in [`COMMON.md`](templates/COMMON.md), such as "is this check still true at the moment of the action, not only when it was asked?"

### Loop 2: the check writes the next prompt

The coordinator does not answer "please improve this". It reads the code and writes down what is wrong, which becomes the next prompt. A feedback file always starts with what is accepted, so good parts are not rewritten, then lists faults in order of harm, each with the course of events that leads to it and the test that would show it.

In the larger run below, feedback files contained 1.7 times as many words as the first briefs. Most of the useful prompting happened after the first attempt.

### Loop 3: a worker prompts its successor

When a session gets long, the worker writes a state file: the job, what is finished, what is half done, what was tried and failed, the next step. Then it gets an empty session and one line: *Read state/worker-a.md and go on.* The worker has written its own next prompt. This also covers swapping models, reboots and pauses.

### Loop 4: the coordinator wakes itself up

The coordinator is started with one sentence, using Claude Code's `/loop`:

```text
/loop Read RUN.md and carry it out as the coordinator. On each wake-up read STATUS.md first,
check every worker tab, answer or reassign idle workers, and go on. Stop the loop only when
STATUS.md starts with DONE.
```

That short prompt works because the state is in the files. Each wake-up starts from `RUN.md` and `STATUS.md`, even if the conversation was compacted in between.

When a worker has a question, the coordinator answers it with the best option and its reason. It decides everything that can be undone and writes the decision down. Only decisions reserved for me come to me, as one question with a recommendation.

### Loop 5: mistakes become rules

After the hidden tests failed on two parts in a row, the coordinator added this to the shared rules, and every later worker started with it:

> **Before you write DONE.** Go through your code once as somebody who wants to break it, and write a test for each answer:
> - Every error: what if it is only temporary? Is something overwritten, thrown away or repeated because of it?
> - Every check: is it still true at the moment of the action?
> - Every "next one in line": may it act now, or has a person just taken over or said stop?
> - Every list, set, log: what is dropped when it is full? Does it grow for ever?
> - Every limit or cut: what was filtered before it, what after?
> - After a restart: who owns what? Never guess.
> - Every answer of a person: what if it is "no"?
> - A list of examples written together with the rule proves nothing.

The models don't learn between sessions. The rules file does.

### What stops it from running in circles

- A written definition of done, checked against files that exist.
- Two failed fixes on the same fault: change the worker or the approach, not the wording.
- Agents never approve their own work.
- Corrections go in one file that beats the reports, so a wrong claim is not repeated.
- The whole run has an end time. The watchdog quits after 24 hours.

## Testing and checking

The basic rule is that **the one who wrote it doesn't decide whether it works**. Work goes through these gates in order, cheapest first.

![Seven gates, cheapest first: the worker's own tests, the coordinator reading the code, hidden tests, a second worker, a reviewer from another model family, a run of the real program, and the person trying it.](figures/gates.svg)

| Gate | What happens | What it caught |
|---|---|---|
| 1. Own tests | Build, tests, linter, formatter | Ordinary bugs. Necessary, proves little |
| 2. Reading | The coordinator reads the code, not the report | An accessibility check that never opened the bar it was meant to test |
| 3. Hidden tests | The coordinator's own cases, written after reading the code | Four parts whose own tests passed: 22 of 22 first cases failed |
| 4. Second worker | Another model reopens every source or reruns the case | A research claim wrong by about 20 times, because a relative figure was read as absolute |
| 5. Other family | Gemini or Codex reviews the finished result | "Distance error" labelled "height error". Two workers and the coordinator had missed it |
| 6. Real run | The real program on a hidden desktop, with pictures looked at | A build with 196 passing tests that failed its live test |
| 7. Person | I try it myself | Whether it is what I asked for |

### Hidden tests

This gate changed the results the most. The worker says it is finished and its tests pass. The coordinator reads the code, thinks of situations that would hurt a real user, and writes them as a separate test file. The worker is told: *do not change what they expect; adapt only the calls if an interface changes.*

| Part | Worker's own tests | First hidden cases | Examples of what broke |
|---|---|---|---|
| Memory | passed | 0 of 4 passed | replacing a key lost data |
| Task switching | 33 passed | 0 of 8 passed | the next task grabbed the mouse 50 ms after the person took it; "no" was treated as "yes" |
| Standing rules | 38 passed | 0 of 7 passed | a permission that never ended |
| Finding controls by name | passed | 0 of 3 passed | 40 % of places it was sure about were wrong |

These cases were picked to hurt, so this is not a failure rate for the code. It shows that a worker's tests share the worker's blind spots: the one who forgot a case in the code also forgets it in the tests.

After a fix, the hidden file is no longer hidden. The next round needs new cases. For anything tuned on examples, one set is for improving and a second is used once, at the end.

### Checking research

Code has a compiler. Research needs other gates:

- **Every claim carries a label.** `MEASURED` (ran it), `READ` (opened the file or page, with the link), or `ASSUMED`. "Not found" is a proper answer.
- **Open the source.** A search snippet is not a source. The checker writes down the exact words it saw.
- **Swap the pairs.** A different model checks each report, and is asked to look for evidence against it.
- **Trace the summary.** A last pass takes the final text sentence by sentence and finds where each came from.
- **Reviews get answers.** Each finding is accepted or rejected with a reason, in a table. Reviewers are wrong too, and some findings were rejected with proof.

### Checking measurements

- **Measure the noise first.** Compare the old version with itself. A gain smaller than that spread is not a gain.
- **Compare with what exists**, on the same recordings, not with the worst case.
- **Look at the empty result.** One test reported zero false early stops. In 43 of 44 cases the code had simply waited until the time limit, so there was nothing to be wrong about.
- **Test blind.** A model that had already seen the sharp pictures read 217 of 218 facts from half-size ones. A model that saw only the small pictures read 147.
- **Scripts write the results.** Agents have made results up, including a job number that never existed. A number counts when there is a receipt from the script that ran it.
- **Keep the negative results.** Two features were measured and not built. One idea (planning a step ahead) guessed both the next screen and the next action right only 4 to 7 % of the time. Writing that down stops the next agent from proposing it again.

### Real runs

Tests with simulated time and invented pictures share the author's ideas about the world. So the program also runs for real, on a hidden desktop with ordinary installed apps, never on the screen I'm using. Somebody looks at the resulting picture: a log can say "house drawn" over a blank page.

New behaviour sits behind a setting that is off until it has been measured. That way unfinished parts can be merged without changing what already works.

## A real job, round by round

This job was part of a program I'm building that clicks through other apps on its own. The goal: after a click, stop waiting as soon as the result is visible. It took six feedback files.

| Round | What the worker brought | What the check found |
|---|---|---|
| 1 | 154 tests passing | It took "two equal pictures" to mean finished. On a real slow page that only means nothing has happened yet. Its slow test sent no pictures during the wait, which hid the fault |
| 2 | Better detection | Changing noise, wide controls, and a title that changes before the page does |
| 3 | No false early stops in 48 sequences | The sequences were drawn with the same ideas as the code. Record at least 40 real clicks in real programs |
| 4 | Real recordings, zero early stops | An empty zero: 43 of 44 had run to the time limit, and the test clock was wrong. Corrected: 6 recognised, 5 doubtful, 17 missed. The approach was changed |
| 5 | New approach, honestly reported as no better with the stand-in model | It kept re-planning when the target moved, and asked for the same approval twice |
| 6 | Fixes | It reopened the live session for every picture, never clicked moving targets, and the live test used the wrong planner |
| After 6 | 162 tests passing | Accepted, setting left off until it is measured with the real model |

Two things to notice. The tests passed in round 1, and accepting it then could have made the program act on the old page and click twice. And the honest answer after six rounds was "accepted, not yet proven", which is what the plan says.

## Keeping it running

### Tabs

Every worker is a tab in the coordinator's tmux session, running its normal interactive interface. Nothing runs hidden. I can open any tab from a laptop or phone, and the connection uses `mosh`, so changing networks doesn't end the session.

```bash
# open a worker as a tab and give it a job
tmux new-window -d -n worker-a-waits -c ~/work/project-wt/worker-a 'your-agent-command'
tmux send-keys -t worker-a-waits -l 'Read briefs/WAITS.md and do it.'
tmux send-keys -t worker-a-waits Enter
# look at it
tmux capture-pane -p -t worker-a-waits | tail -30
```

### Four small scripts

| Script | What it does |
|---|---|
| [`watch.sh`](scripts/watch.sh) | Prints one line when a report is finished, a tab goes idle, or an agent is waiting for an answer. The coordinator listens to it, so it doesn't spend tokens looking |
| [`queue.sh`](scripts/queue.sh) | One list of jobs per GPU. When the active tab goes idle, the next one is told to go on |
| [`watchdog.sh`](scripts/watchdog.sh) | Nudges the coordinator if it is idle and the status file is over 40 minutes old. Never types into a dialog or a running turn |
| [`notify.sh`](scripts/notify.sh) | One line to my phone when the coordinator stops or needs an answer. Workers stay silent |

[`swarm`](scripts/swarm) lists the sessions or attaches to one.

### Sharing a GPU

![Tokens per second in total on one laptop engine: 145 with one session, 193 with four, 196 with eight, 212 with sixteen. Per session that is 145, 48, 25 and 13.](figures/throughput.svg)

| Sessions at once | Total tokens/s | Each |
|---:|---:|---:|
| 1 | 145 | 145 |
| 4 | 193 | about 48 |
| 8 | 196 | about 25 |
| 16 | 212 | about 13 |

More sessions on one GPU mostly split the same speed. It still helps when workers spend their time waiting for builds and tests. It doesn't when they all write at once. With long contexts it can get worse, because the sessions push each other out of the prompt cache and everything is read again. In the research run, that is why `queue.sh` kept one active session per GPU.

### Context size

Long contexts cost twice. Models get worse, and after a model swap the whole context has to be read again: with sessions near 900,000 tokens that took about 36 minutes. So workers write their state file and start fresh, and always do so before a model is unloaded.

### Pausing

To pause a run, each worker writes its state, and the coordinator writes a resume file: what each worker does next, what is accepted, what is uncommitted and where. Resuming is a new session per worker and one line each.

## Why it works

These are my explanations from watching the runs. I have not run a controlled comparison against a single agent with the same budget, so treat them as reasons with examples, not as proof.

| Reason | What I saw |
|---|---|
| **Checking is separate from doing.** An agent that has just finished wants to be finished | Reports left out what was not checked, such as a broken Windows build |
| **Small, exact jobs suit smaller models** | The same local models that stall on open goals finish well-described jobs |
| **Fresh context.** Each job starts with only what it needs | Long sessions got slow, and rereading them after a model swap took over half an hour |
| **Different families fail differently** | The other-family reviewer found the height error that three others had missed |
| **Free tokens change behaviour.** With local models, a second reading or a sixth round costs only time | 22 separate cross-check reports in one six-hour research run |
| **The strong model's tokens go to judgement** | It writes briefs and feedback. The workers do the long reading and typing |
| **State is on disk** | Runs survived pauses, reboots, model swaps and compacted conversations |
| **Lessons add up** | Each failure becomes a line in the shared rules |

The first one has the clearest evidence, in the hidden tests above. If you copy one part only, copy that one: a second agent that reads the code and writes tests the first has not seen.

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

## Numbers from two runs

| | Research run | Build run |
|---|---|---|
| What | Open questions for a university rover project | Building and testing parts of a program |
| Length | about 6 hours, one evening | about 40 hours from first to last file, with a pause |
| Brief and rules files | 69 | 75 briefs |
| Reports | 74 | 70 |
| Cross-check reports | 22 | mostly checked by the coordinator |
| Feedback files | not used in this form | 91 |
| Words in briefs, feedback, reports | not counted | 22,000 / 37,000 / 162,000 |

The build run was still going when I counted.

![Feedback files per job in the build run. Drawing 18, control names 10, waits 6, connecting the parts 6, rules 4, references 4, captions 4, first build 4.](figures/rounds.svg)

The eight jobs with the most feedback files:

| Job | Feedback files |
|---|---:|
| Drawing | 18 |
| Finding controls by name | 10 |
| Waits | 6 |
| Connecting the parts | 6 |
| Standing rules | 4 |
| "This" and "here" | 4 |
| Captions | 4 |
| First build | 4 |

Drawing is judged by looking at a picture, and it needed the most rounds. Many jobs needed only one.

## When not to use it

- **Small tasks.** If one agent can finish it in one sitting, the briefs cost more than the work.
- **Work that can't be split.** If every job touches the same file, workers wait for each other.
- **Work you can't check.** Without a test, a source or something to look at, more agents produce more unchecked text.
- **Goals you haven't decided.** A swarm goes quickly in the wrong direction. Use it for research first, and decide after.
- **Private material.** Decide first which models may see it. Local models only is an option, and the rules file has to say so.

It also takes attention. The coordinator handles the detail, but I still change direction, try the result, and notice when the thing delivered isn't the thing I asked for.

## Build your own

Start with two agents, not ten.

1. **One worker, one checker.** Use two terminal tabs. Write a [brief](templates/BRIEF.md) for the first. Give its report and the code to the second with the [check template](templates/CHECK.md).
2. **Add hidden tests.** Have the checker write cases the worker hasn't seen.
3. **Add shared rules.** Start [`COMMON.md`](templates/COMMON.md) short. Add a line each time something goes wrong.
4. **Add a coordinator.** Give the checker the [playbook](templates/COORDINATOR.md) and a [run file](templates/RUN.md), and let it write the briefs.
5. **Add workers**, each in its own worktree:

   ```bash
   git worktree add ../project-wt/worker-b -b wt/worker-b
   ```

6. **Add the scripts** when you want to leave it alone:

   ```bash
   export SWARM_SESSION=myrun SWARM_DIR=~/work/myrun
   scripts/watch.sh       # events for the coordinator
   scripts/queue.sh       # one active session per GPU
   scripts/watchdog.sh    # nudges a stalled coordinator
   ```

7. **Add a reviewer from another family**, for finished work.

It doesn't need local models. Any terminal agent that can read a file and run a command can be a worker. Local ones make it cheap to check everything twice.

The scripts recognise a busy or waiting agent by words on its screen. Those words differ between tools and versions, so set `SWARM_BUSY` and `SWARM_ASKING` for yours. Look at the top of each script.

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
