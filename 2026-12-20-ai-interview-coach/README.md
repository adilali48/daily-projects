# AI Interview Coach

**[Start a free practice interview](https://interview-coach.adil-ali-1037.chatgpt.site)** · No account or API key required.

Pick ML Engineer, Python Developer, Data Analyst or Frontend Developer. Each English session has five prompts spanning project experience, technical reasoning, problem solving, teamwork and reflection. Edit an answer and run feedback again to see what changed.

## Try it

1. Select ML Engineer and paste a short skills summary such as “Python, SQL and TensorFlow”. You can also choose a UTF-8 .txt file up to 50 KB and 12,000 characters. PDF and Word files are unsupported.
2. Compare the matched keywords with the role list. A skill missing from the text is not evidence that you lack it.
3. Try an experience answer such as “Our team needed faster insights. I built a Python service. We saved 20 hours every week.” Then replace it with your own example. Use only honest measurements.
4. Choose Get feedback, revise your answer, or continue to the next question. The recap lists suggestions across all five answers.
5. In **Session recap**, check **Next practice** for the lowest-scoring topic. Ties go to the earliest question. If all cues are present, try a different role.
6. Select **Download report** to save a UTF-8 text file with the five prompts, coaching tips and a cue checklist. The download excludes answers unless you explicitly include them for that file. The report never includes the full résumé as a separate field. Personalized questions may mention matched skills.

## Run locally

Serve only the static folder from the project directory with Python 3.12.

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open [localhost](http://127.0.0.1:8000/). The checked-in model runs directly in the browser.

## What the model does

Python trains a TF-IDF unigram and bigram logistic regression classifier with seed 48 on 80 original English sentences. The browser uses its exported weights to look for context, personal actions and outcomes in experience and teamwork answers. Other feedback uses transparent role-specific rules. A cue count measures detected patterns only. A technically incorrect answer can still match keywords.

On 20 separate, balanced, hand-written example sentences, accuracy was **16/20 (80%)** versus **5/20 (25%)** for a constant-class baseline. Macro F1 was 0.783. Training and evaluation examples have no exact overlap but share an author and style. These figures describe sentence labels, not coaching accuracy, résumé quality or hiring outcomes. The question bank is fixed with skill-based substitutions.

## Retrain and test

Use an activated virtual environment and Node.js 22 or newer.

```sh
python -m pip install -r requirements.txt -r quality.txt
bash check.sh
python train.py
```

Training regenerates dist/model.js. The quality script checks the saved model against retraining, compares JavaScript and Python on 100 sentences, exercises role and input handling, runs Ruff, mypy, pytest, coverage and two scoped Semgrep rules, and writes a runtime CycloneDX SBOM via pip-audit. The audit requires network access and covers the five pinned model dependencies. No user answers are used for training.

## Privacy and limitations

The app holds typed input in the current tab without writing it to storage. Listen and Dictate depend on browser speech support. Dictation can send audio to a browser provider and requires a user action. Avoid confidential material. See [SECURITY.md](SECURITY.md).
