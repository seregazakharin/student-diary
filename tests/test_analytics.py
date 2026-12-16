def test_forecast(diary):
    url = "/students/1/grades/1"
    grade = {"score": 49, "lessons_left": 5}
    assert diary.put(url, json=grade).status_code == 200
    forecast = diary.get("/students/1/forecast").json()
    assert forecast["at_risk"] == ["Алгебра"]
    assert forecast["subjects"][0]["targets"] == [60, 70, 80, 90, 100]
    risks = diary.get("/risks?faculty_id=1&year=1").json()
    assert risks[0]["student"]["id"] == 1
    assert diary.get("/risks?faculty_id=1&year=2").json() == []

    # Ровно половина проходного балла на середине курса
    grade["score"] = 50
    assert diary.put(url, json=grade).status_code == 200
    assert diary.get("/students/1/forecast").json()["at_risk"] == []
    assert diary.get("/risks?faculty_id=1&year=1").json() == []


def test_invalid_grade(diary):
    url = "/students/1/grades/1"
    assert (
        diary.put(url, json={"score": 101, "lessons_left": 0}).status_code
        == 422
    )
    assert (
        diary.put(url, json={"score": 30, "lessons_left": 11}).status_code
        == 422
    )
    assert diary.get("/students/1/forecast").json()["subjects"] == []


def test_ranking(diary):
    second = {"first_name": "Иван", "last_name": "Ким", "group_id": 1}
    diary.post("/students", json=second)
    diary.put("/students/1/grades/1", json={"score": 60, "lessons_left": 3})
    diary.put("/students/2/grades/1", json={"score": 80, "lessons_left": 3})
    ranking = diary.get("/ranking?group_id=1").json()
    assert [row["student_id"] for row in ranking] == [2, 1]
    assert ranking[0]["rank"] == 1
    assert ranking[0]["average"] == 80

    diary.put("/students/1/grades/1", json={"score": 80, "lessons_left": 3})
    ranking = diary.get("/ranking?group_id=1").json()
    assert [row["rank"] for row in ranking] == [1, 1]
