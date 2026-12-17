# Student User Guide

## 1. Create Your Account

Ask your teacher for the student identifier assigned to you (e.g.
`Student_13`), then register:

`POST /api/auth/register` with:
- `username` - choose one
- `password` - at least 8 characters
- `role` - `student`
- `student_id` - the identifier your teacher uses for your answer sheet

## 2. Log In

`POST /api/auth/login` with your username and password. You receive an
`access_token`. Send it as `Authorization: Bearer <token>` with every request.

## 3. View Your Results

`GET /api/students/me/results`

Returns only **your** results, and only after your teacher has published
them. You cannot see:

- other students' results,
- your own results before they are published,
- draft or AI-generated marks that are still under review.

Each result contains the examination id, your final marks, any teacher notes,
and the publication status.

## 4. Privacy and Security

- Your password is stored only as a salted hash - nobody can read it.
- Your login session can be ended any time with `POST /api/auth/logout`.
- If you believe you can see another student's data, report it to your
  teacher immediately - that would be a security defect.
