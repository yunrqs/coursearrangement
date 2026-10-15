"""核心资源的 CRUD 路由定义。"""
from app.api.crud import create_crud_router
from app.models import Teacher, Class, Classroom, Course
from app.schemas import (
    TeacherCreate, TeacherRead, TeacherUpdate,
    ClassCreate, ClassRead, ClassUpdate,
    ClassroomCreate, ClassroomRead, ClassroomUpdate,
    CourseCreate, CourseRead, CourseUpdate,
)

teacher_router = create_crud_router(Teacher, TeacherRead, TeacherCreate, TeacherUpdate, "/teachers", "教师")
class_router = create_crud_router(Class, ClassRead, ClassCreate, ClassUpdate, "/classes", "班级")
classroom_router = create_crud_router(Classroom, ClassroomRead, ClassroomCreate, ClassroomUpdate, "/classrooms", "教室")
course_router = create_crud_router(Course, CourseRead, CourseCreate, CourseUpdate, "/courses", "课程")