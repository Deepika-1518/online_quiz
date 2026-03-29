from flask import Flask, render_template, url_for, flash, redirect, request, session
from flask_login import LoginManager, login_user, current_user, logout_user, login_required
from flask_bcrypt import Bcrypt
from models import db, User, Category, Question, Result
import random

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key_here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///quiz.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route("/")
@app.route("/home")
def home():
    return render_template('home.html')

@app.route("/register", methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return redirect(url_for('register'))
            
        user_exists = User.query.filter_by(username=username).first()
        if user_exists:
            flash('Username already exists. Please choose a different one.', 'danger')
            return redirect(url_for('register'))
            
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        user = User(username=username, password=hashed_password)
        db.session.add(user)
        db.session.commit()
        flash('Your account has been created! You are now able to log in', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route("/login", methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and bcrypt.check_password_hash(user.password, password):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('home'))
        else:
            flash('Login Unsuccessful. Please check username and password', 'danger')
    return render_template('login.html')

@app.route("/logout")
def logout():
    logout_user()
    return redirect(url_for('home'))

@app.route("/dashboard")
@login_required
def dashboard():
    categories = Category.query.all()
    user_results = Result.query.filter_by(user_id=current_user.id).order_by(Result.timestamp.desc()).all()
    return render_template('dashboard.html', categories=categories, results=user_results)

@app.route("/quiz/<int:category_id>", methods=['GET', 'POST'])
@login_required
def quiz(category_id):
    category = Category.query.get_or_404(category_id)
    questions = Question.query.filter_by(category_id=category_id).all()
    
    if not questions:
        flash('No questions found for this category!', 'warning')
        return redirect(url_for('dashboard'))
    
    # Randomize questions for the attempt
    random.shuffle(questions)
    # Take only first 10 questions or all if less than 10
    questions = questions[:10]
    
    if request.method == 'POST':
        score = 0
        total = len(questions)
        for q in questions:
            selected_option = request.form.get(f'question_{q.id}')
            if selected_option and int(selected_option) == q.correct_answer:
                score += 1
        
        result = Result(user_id=current_user.id, category_id=category_id, score=score, total_questions=total)
        db.session.add(result)
        db.session.commit()
        
        flash(f'Quiz completed! Your score: {score}/{total}', 'success')
        return redirect(url_for('result', result_id=result.id))
        
    return render_template('quiz.html', category=category, questions=questions)

@app.route("/result/<int:result_id>")
@login_required
def result(result_id):
    result = Result.query.get_or_404(result_id)
    if result.user_id != current_user.id:
        flash('Access denied!', 'danger')
        return redirect(url_for('home'))
    return render_template('result.html', result=result)

@app.route("/leaderboard")
def leaderboard():
    # Show top scores per category
    categories = Category.query.all()
    leaderboard_data = {}
    for cat in categories:
        top_scores = Result.query.filter_by(category_id=cat.id).order_by(Result.score.desc()).limit(5).all()
        leaderboard_data[cat.name] = top_scores
    return render_template('leaderboard.html', leaderboard_data=leaderboard_data)

# Admin Routes
@app.route("/admin")
@login_required
def admin_panel():
    if current_user.role != 'admin':
        flash('Admin access required!', 'danger')
        return redirect(url_for('home'))
    categories = Category.query.all()
    questions = Question.query.all()
    return render_template('admin/panel.html', categories=categories, questions=questions)

@app.route("/admin/add_category", methods=['GET', 'POST'])
@login_required
def add_category():
    if current_user.role != 'admin':
        flash('Admin access required!', 'danger')
        return redirect(url_for('home'))
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        category = Category(name=name, description=description)
        db.session.add(category)
        db.session.commit()
        flash('Category added successfully!', 'success')
        return redirect(url_for('admin_panel'))
    return render_template('admin/add_category.html')

@app.route("/admin/add_question", methods=['GET', 'POST'])
@login_required
def add_question():
    if current_user.role != 'admin':
        flash('Admin access required!', 'danger')
        return redirect(url_for('home'))
    categories = Category.query.all()
    if request.method == 'POST':
        category_id = request.form.get('category_id')
        question_text = request.form.get('question_text')
        option1 = request.form.get('option1')
        option2 = request.form.get('option2')
        option3 = request.form.get('option3')
        option4 = request.form.get('option4')
        correct_answer = int(request.form.get('correct_answer'))
        
        question = Question(category_id=category_id, question_text=question_text,
                            option1=option1, option2=option2, option3=option3, option4=option4,
                            correct_answer=correct_answer)
        db.session.add(question)
        db.session.commit()
        flash('Question added successfully!', 'success')
        return redirect(url_for('admin_panel'))
    return render_template('admin/add_question.html', categories=categories)

@app.route("/admin/edit_question/<int:question_id>", methods=['GET', 'POST'])
@login_required
def edit_question(question_id):
    if current_user.role != 'admin':
        flash('Admin access required!', 'danger')
        return redirect(url_for('home'))
    question = Question.query.get_or_404(question_id)
    categories = Category.query.all()
    if request.method == 'POST':
        question.category_id = request.form.get('category_id')
        question.question_text = request.form.get('question_text')
        question.option1 = request.form.get('option1')
        question.option2 = request.form.get('option2')
        question.option3 = request.form.get('option3')
        question.option4 = request.form.get('option4')
        question.correct_answer = int(request.form.get('correct_answer'))
        db.session.commit()
        flash('Question updated successfully!', 'success')
        return redirect(url_for('admin_panel'))
    return render_template('admin/edit_question.html', question=question, categories=categories)

@app.route("/admin/delete_question/<int:question_id>", methods=['POST'])
@login_required
def delete_question(question_id):
    if current_user.role != 'admin':
        flash('Admin access required!', 'danger')
        return redirect(url_for('home'))
    question = Question.query.get_or_404(question_id)
    db.session.delete(question)
    db.session.commit()
    flash('Question deleted successfully!', 'success')
    return redirect(url_for('admin_panel'))

@app.route("/admin/delete_category/<int:category_id>", methods=['POST'])
@login_required
def delete_category(category_id):
    if current_user.role != 'admin':
        flash('Admin access required!', 'danger')
        return redirect(url_for('home'))
    category = Category.query.get_or_404(category_id)
    # Check if category has questions
    if category.questions:
        flash('Cannot delete category with existing questions!', 'danger')
    else:
        db.session.delete(category)
        db.session.commit()
        flash('Category deleted successfully!', 'success')
    return redirect(url_for('admin_panel'))

@app.route("/admin/output")
@login_required
def admin_output():
    if current_user.role != 'admin':
        flash('Admin access required!', 'danger')
        return redirect(url_for('home'))
    # This page can show system stats or generated reports
    user_count = User.query.count()
    category_count = Category.query.count()
    question_count = Question.query.count()
    result_count = Result.query.count()
    
    return render_template('admin/output.html', 
                           user_count=user_count, 
                           category_count=category_count, 
                           question_count=question_count, 
                           result_count=result_count)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Create a default admin user if not exists
        if not User.query.filter_by(username='admin').first():
            hashed_password = bcrypt.generate_password_hash('admin123').decode('utf-8')
            admin = User(username='admin', password=hashed_password, role='admin')
            db.session.add(admin)
            db.session.commit()
    app.run(debug=True)
