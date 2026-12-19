# Prompts Log

Tool used: Gemini

## 1. Checking repository compliance (2026-12-19)
Prompt:
> I have an assignment here and I need to make sure everything meets the requirements: https://github.com/aaa654552/blockchain-assignment-1/tree/assignment-1
> (assignment PDF attached)

Result:
Received a review of the repository against the assignment requirements and a list of missing items (`interface: handmade` in `client.py`, `README.md`, `PROMPTS.md`, `report/draft.md`, and minor edge cases).

## 2. Generating README.md (2026-12-19)
Prompt:
> Write the repository README.md stating that this README was written with the help of Gemini.

Result:
Generated `README.md` covering how to run the program, chosen hash algorithm (SHA-256), project structure, Merkle tree authorship, learning-project warning, and known limits, with disclosure that `README.md` was written by Gemini.

## 3. Git commit and push commands (2026-12-19)
Prompt:
> How do I commit `README.md` under Gemini's name and push the changes to the `assignment-1` branch?

Result:
Received git CLI commands (`cd`, `git -c user.name="Gemini" ... commit`, `git pull --rebase`, and `git push origin assignment-1`).