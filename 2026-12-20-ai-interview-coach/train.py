"""Train a small English sentence classifier and export linear weights to JS."""
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import make_pipeline

# Original practice fragments. Each vertical bar separates a training example.
TRAIN = {
    "context": """Our team needed faster insights|The problem was a slow checkout|Our goal was to fix errors|We were facing a deadline|I was responsible for uptime|The client wanted a dashboard|My task was to improve quality|Our biggest challenge was noisy data|During my internship we had a backlog|We had to meet a target|I was asked to review a service|The project required accurate predictions|At my last job our model was slow|Users were reporting broken forms|We struggled with missing records|The app was crashing daily|I worked on a forecasting project|I needed to solve a problem|We noticed a drop in sales|The system had frequent failures""",
    "action": """I built a Python service|I implemented the fix|I tested three options|I trained a model|I chose a simple baseline|I designed a schema|I added unit tests|I wrote a script|I compared several models|I used cross validation|I worked with the team to debug it|I checked the logs|I led a review|I cleaned the data|I split the dataset|I proposed a change|I ran an experiment|I created a dashboard|I investigated the bottleneck|I optimized the queries""",
    "result": """As a result we saved time|Latency dropped by half|The team saved hours every week|Errors went down|This reduced the wait|Performance improved significantly|The change increased sales|We achieved our target|We cut response time|The result was fewer failures|Accuracy rose by five points|The release shipped on time|Users reported fewer bugs|This led to faster reporting|We delivered ahead of schedule|Our revenue grew|It reduced costs by a third|We saw an improvement|I learned to check assumptions|Response times fell""",
    "other": """I enjoy programming|Python is popular|It depends on the data|A key identifies a row|The model learns patterns|There are many methods|An index speeds up reads|Precision measures correct positives|I am curious about this role|I like teamwork|I think this is useful|Yes absolutely|That makes sense|Training and testing are different|It is important to measure quality|SQL is a query language|A function returns a value|The first option seems better|I would ask for more details|One approach is caching""",
}
EVAL = {
    "context": ["Our goal was lower latency", "My task was to repair imports",
                "The team had a tight deadline", "Customers could not sign in",
                "We needed a more reliable service"],
    "action": ["I tested the API", "I built a pipeline", "I rewrote our reports",
               "I compared two approaches", "I added a caching layer"],
    "result": ["Costs dropped by ten percent", "We saved two days per release",
               "The result was better recall", "This improved customer retention",
               "Support tickets halved"],
    "other": ["I enjoy designing products", "A table contains records",
              "A model predicts labels", "I like solving puzzles", "I love learning"],
}


def examples(groups):
    return [(line.strip(), label) for label, lines in groups.items() for line in lines]


def train():
    rows = examples({k: v.split("|") for k, v in TRAIN.items()})
    test = examples(EVAL)
    x, y = zip(*rows, strict=True)
    xt, yt = zip(*test, strict=True)
    if set(x) & set(xt) or len(set(x)) != len(x):
        raise ValueError("Duplicate training or evaluation sentence")
    pipeline = make_pipeline(
        TfidfVectorizer(token_pattern=r"[a-z]+", ngram_range=(1, 2)),
        LogisticRegression(C=6, random_state=48, max_iter=500),
    ).fit(x, y)
    vec, clf = pipeline.steps[0][1], pipeline.steps[1][1]
    pred = pipeline.predict(xt)
    metrics = dict(zip(["train", "test", "baseline", "accuracy", "macro_f1"],
                       [len(x), len(xt), 0.25, accuracy_score(yt, pred),
                        f1_score(yt, pred, average="macro")], strict=True))
    model = {"labels": clf.classes_.tolist(), "bias": clf.intercept_.tolist(),
             "features": {k: [vec.idf_[i], *clf.coef_[:, i]] for k, i in vec.vocabulary_.items()}}
    return model, metrics, pipeline


if __name__ == "__main__":
    model, metrics, _ = train()
    path = Path(__file__).parent / "dist" / "model.js"
    path.write_text("const model = " + json.dumps(model, allow_nan=False) + ";\n", encoding="utf8")
    print(json.dumps(metrics, indent=2))
