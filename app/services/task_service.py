from app.extensions import db
from app.models import Task, TaskSubmission


class TaskService:
    @staticmethod
    def create_task(title, description, category, price, deadline, creator_id):
        task = Task(
            title=title,
            description=description,
            category=category,
            price=price,
            deadline=deadline,
            creator_id=creator_id,
            status="pending",
        )
        db.session.add(task)
        db.session.commit()
        return task

    @staticmethod
    def get_available_tasks():
        return Task.query.filter_by(status="pending").all()

    @staticmethod
    def assign_task(task_id, worker_id):
        task = Task.query.get(task_id)
        if not task or task.status != "pending":
            return None, "Task is not available"

        task.status = "in_progress"
        task.worker_id = worker_id
        db.session.commit()
        return task, None

    @staticmethod
    def submit_task(task_id, worker_id, content):
        task = Task.query.get(task_id)
        if not task or task.worker_id != worker_id:
            return None, "Task not found or not assigned to this worker"

        submission = TaskSubmission(task_id=task_id, worker_id=worker_id, content=content, status="pending")
        task.status = "review"
        db.session.add(submission)
        db.session.commit()
        return submission, None

    @staticmethod
    def get_submissions():
        return TaskSubmission.query.join(Task).filter(Task.status == "review").all()

    @staticmethod
    def moderate_submission(submission_id, approved):
        submission = TaskSubmission.query.get(submission_id)
        if not submission:
            return None, "Submission not found"

        task = submission.task
        submission.status = "approved" if approved else "rejected"
        task.status = "completed" if approved else "rejected"
        db.session.commit()
        return task, None
