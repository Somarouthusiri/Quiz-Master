import unittest
import json
from app import app, db, User, Quiz, Question, Option, QuizAttempt

class QuizMakerTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()

        with app.app_context():
            db.create_all()
            # Create a user
            user = User(username='TestUser', email='test@example.com')
            user.set_password('password123')
            db.session.add(user)
            db.session.commit()

            # Create a quiz
            quiz = Quiz(
                title='Sample Test Quiz',
                description='Testing description',
                category='Technology',
                difficulty='Easy',
                time_limit=5,
                creator_id=user.id
            )
            db.session.add(quiz)
            db.session.flush()

            q1 = Question(quiz_id=quiz.id, question_text='What is 2+2?', explanation='2+2 equals 4', order=1)
            db.session.add(q1)
            db.session.flush()

            db.session.add(Option(question_id=q1.id, option_text='3', is_correct=False))
            db.session.add(Option(question_id=q1.id, option_text='4', is_correct=True))
            db.session.add(Option(question_id=q1.id, option_text='5', is_correct=False))

            db.session.commit()
            self.user_id = user.id
            self.quiz_id = quiz.id
            self.q1_id = q1.id

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def test_home_page_public(self):
        # Home page should be publicly accessible
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'QuizMaster', response.data)
        self.assertIn(b'Sample Test Quiz', response.data)

    def test_unauthenticated_actions_redirect_to_login(self):
        # Clicking Explore Quizzes without login redirects to login
        res_explore = self.client.get('/quizzes')
        self.assertEqual(res_explore.status_code, 302)
        self.assertIn('/login?next=/quizzes', res_explore.headers.get('Location', ''))

        # Clicking Create Quiz without login redirects to login
        res_create = self.client.get('/quiz/create')
        self.assertEqual(res_create.status_code, 302)
        self.assertIn('/login?next=/quiz/create', res_create.headers.get('Location', ''))

    def test_authenticated_actions_load_directly(self):
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.user_id
            sess['username'] = 'TestUser'

        # When logged in, /quizzes loads directly
        res_quizzes = self.client.get('/quizzes')
        self.assertEqual(res_quizzes.status_code, 200)
        self.assertIn(b'Explore Quizzes', res_quizzes.data)

        # When logged in, /quiz/create loads directly
        res_create = self.client.get('/quiz/create')
        self.assertEqual(res_create.status_code, 200)
        self.assertIn(b'Quiz Builder', res_create.data)

    def test_user_registration_and_login(self):
        # Register
        res = self.client.post('/register', data={
            'username': 'NewStudent',
            'email': 'student@example.com',
            'password': 'secretpassword',
            'confirm_password': 'secretpassword'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'NewStudent', res.data)

        # Logout
        self.client.get('/logout')

        # Login
        res_login = self.client.post('/login', data={
            'login_id': 'NewStudent',
            'password': 'secretpassword'
        }, follow_redirects=True)
        self.assertEqual(res_login.status_code, 200)
        self.assertIn(b'NewStudent', res_login.data)

    def test_create_quiz_api(self):
        # Login first
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.user_id
            sess['username'] = 'TestUser'

        payload = {
            'title': 'AI & Machine Learning Basics',
            'description': 'Test your machine learning knowledge',
            'category': 'Technology',
            'difficulty': 'Medium',
            'time_limit': 10,
            'questions': [
                {
                    'question_text': 'What does CNN stand for in deep learning?',
                    'explanation': 'Convolutional Neural Networks are widely used for image analysis.',
                    'options': ['Convolutional Neural Network', 'Complex Neural Node', 'Central Network Node', 'Common Neural Net'],
                    'correct_option': 0
                }
            ]
        }

        res = self.client.post('/quiz/create',
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertTrue(data['success'])
        self.assertIn('quiz_id', data)

    def test_take_and_submit_quiz(self):
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.user_id
            sess['username'] = 'TestUser'

        # Get API quiz data
        res_api = self.client.get(f'/api/quiz/{self.quiz_id}')
        self.assertEqual(res_api.status_code, 200)
        quiz_data = json.loads(res_api.data)
        self.assertEqual(quiz_data['total_questions'], 1)
        
        correct_option_id = None
        for opt in quiz_data['questions'][0]['options']:
            if opt['text'] == '4':
                correct_option_id = opt['id']

        # Submit quiz answer
        submit_payload = {
            'answers': {str(self.q1_id): correct_option_id},
            'time_taken': 12
        }

        res_submit = self.client.post(
            f'/quiz/{self.quiz_id}/submit',
            data=json.dumps(submit_payload),
            content_type='application/json'
        )
        self.assertEqual(res_submit.status_code, 200)
        submit_res = json.loads(res_submit.data)
        self.assertTrue(submit_res['success'])

        # Check Result Page
        attempt_id = submit_res['attempt_id']
        res_result = self.client.get(f'/quiz/result/{attempt_id}')
        self.assertEqual(res_result.status_code, 200)
        self.assertIn(b'1/1', res_result.data)
        self.assertIn(b'100.0%', res_result.data)
        self.assertIn(b'2+2 equals 4', res_result.data)

if __name__ == '__main__':
    unittest.main()
