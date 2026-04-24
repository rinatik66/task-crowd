from marshmallow import Schema, fields

class UserSchema(Schema):
    id = fields.Int(dump_only=True)
    email = fields.Email(required=True)
    password = fields.Str(required=True, load_only=True)
    role = fields.Str(required=True, validate=lambda x: x in ['customer', 'worker', 'admin'])

class TaskSchema(Schema):
    id = fields.Int(dump_only=True)
    title = fields.Str(required=True)
    description = fields.Str(required=True)
    status = fields.Str(dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    creator_id = fields.Int(dump_only=True)
    worker_id = fields.Int(dump_only=True)

class SubmissionSchema(Schema):
    id = fields.Int(dump_only=True)
    content = fields.Str(required=True)
    submitted_at = fields.DateTime(dump_only=True)
    task_id = fields.Int(dump_only=True)
    worker_id = fields.Int(dump_only=True)

class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.Str(required=True)

class TokenSchema(Schema):
    access_token = fields.Str()
    user_id = fields.Int()
    role = fields.Str() 