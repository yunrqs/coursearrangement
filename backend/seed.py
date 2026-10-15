"""初始化数据库：建表 + 插入示例数据。

用法（在 backend 目录下）：
    python seed.py

前提：MySQL 已建好名为 scheduling 的库，且 .env 中 DATABASE_URL 配置正确。
"""
from app.core.database import Base, engine, SessionLocal
from app.models import Teacher, Class, Classroom, Course, TimeSlot


def create_tables():
    Base.metadata.create_all(bind=engine)
    print("已建表")


def seed():
    db = SessionLocal()
    try:
        # 教师
        teachers = [
            Teacher(name="张伟", code="T001", title="教授"),
            Teacher(name="李娜", code="T002", title="副教授"),
            Teacher(name="王强", code="T003", title="讲师"),
        ]
        db.add_all(teachers)

        # 班级
        classes = [
            Class(name="软件工程2023级1班", code="SE2023-1", student_count=40),
            Class(name="软件工程2023级2班", code="SE2023-2", student_count=38),
            Class(name="计算机科学2023级1班", code="CS2023-1", student_count=45),
        ]
        db.add_all(classes)

        # 教室
        classrooms = [
            Classroom(name="教学楼A-101", code="A101", capacity=60, room_type="普通"),
            Classroom(name="教学楼A-102", code="A102", capacity=60, room_type="普通"),
            Classroom(name="实验楼B-201", code="B201", capacity=50, room_type="机房"),
            Classroom(name="实验楼B-202", code="B202", capacity=50, room_type="机房"),
        ]
        db.add_all(classrooms)

        db.flush()  # 取得各类 ID

        # 课程（教师 + 班级 + 周学时）
        courses = [
            Course(name="数据结构", code="C001", teacher_id=teachers[0].id, class_id=classes[0].id, weekly_hours=4),
            Course(name="数据库原理", code="C002", teacher_id=teachers[1].id, class_id=classes[0].id, weekly_hours=4),
            Course(name="操作系统", code="C003", teacher_id=teachers[2].id, class_id=classes[1].id, weekly_hours=4),
            Course(name="程序设计基础", code="C004", teacher_id=teachers[0].id, class_id=classes[2].id, weekly_hours=2, need_room_type="机房"),
        ]
        db.add_all(courses)

        # 时间段：周一~周五，每天 4 大节
        timeslots = []
        for day in range(1, 6):  # 周一 ~ 周五
            for start in range(1, 8, 2):  # 1, 3, 5, 7
                timeslots.append(TimeSlot(day_of_week=day, start_period=start, end_period=start + 1))
        db.add_all(timeslots)

        db.commit()
        print("示例数据已插入")
    finally:
        db.close()


if __name__ == "__main__":
    create_tables()
    seed()