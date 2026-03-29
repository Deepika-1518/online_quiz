from app import app, db, bcrypt
from models import User, Category, Question

def seed_data():
    with app.app_context():
        db.create_all()
        
        # Helper function to get or create a category
        def get_or_create_category(name, description):
            category = Category.query.filter_by(name=name).first()
            if not category:
                category = Category(name=name, description=description)
                db.session.add(category)
                db.session.commit()
            return category

        # Create categories
        aptitude = get_or_create_category('Aptitude', 'Logical and quantitative reasoning questions.')
        programming = get_or_create_category('Programming', 'Questions about Python, Flask, and general coding.')
        gk = get_or_create_category('General Knowledge', 'World facts and current affairs.')

        # Helper function to add question if it doesn't exist
        def add_question_if_not_exists(category_id, text, **kwargs):
            exists = Question.query.filter_by(category_id=category_id, question_text=text).first()
            if not exists:
                q = Question(category_id=category_id, question_text=text, **kwargs)
                db.session.add(q)
                db.session.commit()

        # Questions for Aptitude
        add_question_if_not_exists(aptitude.id, 'What is the next number in the series: 2, 6, 12, 20, 30, ...?',
                                 option1='36', option2='40', option3='42', option4='44', correct_answer=3)
        add_question_if_not_exists(aptitude.id, 'A car travels 300 km in 5 hours. What is its average speed?',
                                 option1='50 km/h', option2='60 km/h', option3='70 km/h', option4='80 km/h', correct_answer=2)
        
        # Questions for Programming
        add_question_if_not_exists(programming.id, 'What does HTML stand for?',
                                 option1='Hyper Text Markup Language', option2='Hyperlinks and Text Markup Language', 
                                 option3='Home Tool Markup Language', option4='Highly Technical Modern Language', correct_answer=1)
        add_question_if_not_exists(programming.id, 'Which of these is NOT a Python data type?',
                                 option1='List', option2='Tuple', option3='Dictionary', option4='Class', correct_answer=4)
        
        # Questions for GK
        add_question_if_not_exists(gk.id, 'Which is the largest ocean on Earth?',
                                 option1='Atlantic Ocean', option2='Indian Ocean', option3='Arctic Ocean', option4='Pacific Ocean', correct_answer=4)
        add_question_if_not_exists(gk.id, 'Who painted the Mona Lisa?',
                                 option1='Vincent van Gogh', option2='Leonardo da Vinci', option3='Pablo Picasso', option4='Claude Monet', correct_answer=2)
        
        print("Database seeding completed (checked for duplicates)!")

if __name__ == '__main__':
    seed_data()
