# Your guide: building with AI like a senior developer

This file is for you, not for the agent.

## The one idea
A senior developer treats AI like a fast junior teammate. The AI types. **You decide, check and own.** If you cannot explain a piece of code, it is not finished.

## The loop for every feature
1. **Spec:** know what "done" means before asking. (The prompts in `PROMPTS.md` do this.)
2. **Plan:** the agent proposes, you question it. Changing a plan is cheap; changing code is not.
3. **Branch:** `git checkout -b feat/F02-collector`
4. **Build small:** one step, run it, commit.
5. **Verify:** run the commands yourself. "All tests pass" from an agent is a claim, not proof.
6. **Review:** read `git diff main`. Then ask a second chat to review it.
7. **Document and merge:** read the feature doc, explain it aloud, merge.

## Habits that matter
- **One chat, one feature.** Long chats make agents confused. Your memory is in the files, not the chat.
- **Give context, not only orders.** Goal, limits, what not to do, how to check.
- **Paste full errors.** Not "it is not working".
- **Ask "why" and "what else could we do".** This is how you learn.
- **Say no.** Agents like to add extra things. Extra code is extra bugs.
- **Look at real data.** Open chunks, answers and graph links with your eyes. In AI projects most bugs do not crash; they give quietly wrong results.
- **Undo early.** If the agent is going in circles, go back to the last commit and start a new chat with a better prompt.
- **Protect secrets.** Keys go in `.env`. Never paste them in a chat.

## Words you will hear at work
| Word | Meaning |
|------|---------|
| Spec | Written description of what to build |
| Branch | A separate line of work in git |
| Pull request (PR) | Asking to merge your branch, with review |
| Code review | Someone else reads your change |
| CI | A server runs your tests on every push |
| Technical debt | Shortcuts you must repair later |

## Using free tools
Free limits change often, so check each tool's own page. Options seen in December 2026 include Google Antigravity (weekly quota), GitHub Copilot Free and Kiro (monthly credits). If you are a student, look at the GitHub Student Developer Pack.

- Most current agents read `AGENTS.md`. If one does not, use the "Start or switch tools" prompt.
- Save the strongest tool for planning and hard bugs.
- Commit before you switch tools.

## Your jobs (the AI must not do these for you)
- Choose the seed papers.
- Write and check the 150 questions. Finish the dev set (50) by 3 January and freeze the test set (100) before F07 starts. That is about 10 a day for two weeks. If you fall behind, move F07 later. Do not lower the checking quality.
- Label 30 answers and 100 graph links by hand.
- Write the conclusions of your report.

## Senior warnings for this project
1. **The evaluation is the project.** A pretty UI with no numbers is just another chatbot.
2. **Free LLM limits are your tightest resource.** Full text of 500 papers is millions of tokens. That is why F10 estimates first and caches everything.
3. **The graph may not win.** That is fine. Explain where and why.
4. **If you are late,** cut F13 to F15 to a small demo. Never cut F06 or F16.

## Today (21 December)
1. Unzip the kit into a folder named `papergraph`.
2. Install Git, Docker, Python, `uv` and one coding agent.
3. Request a Semantic Scholar API key. It can take time to arrive.
4. Run `git init`, then commit these files: `git add . && git commit -m "Add project docs"`
5. Open the agent in the folder and paste the F01 prompt.
