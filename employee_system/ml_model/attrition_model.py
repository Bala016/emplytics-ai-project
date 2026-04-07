import pandas as pd
from sklearn.linear_model import LogisticRegression

# Sample training data

data = {
    "rating": [2,4,6,8,9,3,5,7],
    "projects": [1,2,3,4,5,1,2,3],
    "salary": [20000,30000,40000,60000,70000,25000,35000,50000],
    "attrition":[1,1,0,0,0,1,0,0]
}

df = pd.DataFrame(data)

X = df[["rating","projects","salary"]]
y = df["attrition"]

model = LogisticRegression()
model.fit(X,y)

def predict_attrition(rating,projects,salary):

    prediction = model.predict([[rating,projects,salary]])

    if prediction[0] == 1:
        return "High Attrition Risk"
    else:
        return "Low Attrition Risk"