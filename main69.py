from datetime import date
from flask import Flask, abort, render_template, redirect, url_for, flash
from flask_bootstrap import Bootstrap5
from flask_ckeditor import CKEditor
#from flask_gravatar import Gravatar
from flask_login import UserMixin, login_user, LoginManager, current_user, logout_user, login_required
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import relationship, DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Text, ForeignKey
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
# Import your forms from the forms.py
from forms import CreatePostForm, SignUpF, LoginF, CommentForm
from typing import List
from flask_migrate import Migrate


app = Flask(__name__)
app.config['SECRET_KEY'] = '8BYkEfBA6O6donzWlSihBXox7C0sKR6b'

# Configure text editor con cke
ckeditor = CKEditor(app)
Bootstrap5(app)

# CREATE DATABASE
class Base(DeclarativeBase):
    pass


# Configure db con sqlachemy
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:////Users/csierra/Library/Mobile Documents/com~apple~CloudDocs/Python/Backend/day-69-starting-files-blog-with-users/instance/posts.db'
db = SQLAlchemy(model_class=Base)
db.init_app(app)
migrate = Migrate(app,db)
# Configure Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


# CONFIGURE TABLES
class BlogPost(db.Model):
    __tablename__ = "blog_posts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(250), unique=True, nullable=False)
    subtitle: Mapped[str] = mapped_column(String(250), nullable=False)
    date: Mapped[str] = mapped_column(String(250), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    author: Mapped["User"] = relationship(back_populates="posts")
    img_url: Mapped[str] = mapped_column(String(250), nullable=False)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    comments: Mapped[List["Comment"]] = relationship(back_populates="post",cascade="all, delete-orphan")


# Create a User table for all your registered users. 
class User(UserMixin,db.Model):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(100), unique=True)
    password: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(1000))
    posts: Mapped[List["BlogPost"]] = relationship(back_populates="author")
    comments: Mapped[List["Comment"]] = relationship(back_populates="author")
    role: Mapped[str] = mapped_column(String(30), nullable=False, server_default="user")

#Create a comments table for all your registered users. 
class Comment(db.Model):
    __tablename__ = "comments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    author: Mapped["User"] = relationship(back_populates="comments")
    post_id: Mapped[int] = mapped_column(ForeignKey("blog_posts.id"))
    post: Mapped["BlogPost"] = relationship(back_populates="comments")


# with app.app_context():
#     db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return db.get_or_404(User,int(user_id))

def roles_req(*roles):
    def decorator(func):
        @wraps(func)
        def wrapper(*args,**kwargs):
            if current_user.role not in roles:
                abort(403)
            return func(*args,**kwargs)
        return wrapper
    return decorator

# TODO: Use Werkzeug to hash the user's password when creating a new user.
@app.route('/register', methods=["GET","POST"])
def register():
    form = SignUpF()
    if form.validate_on_submit():
        email=form.email.data
        user = db.session.execute(db.select(User).where(User.email == email)).scalar_one_or_none()
        if user:
            flash("Email already registered please signin")
            return redirect(url_for('login'))
        newuser = User()
        tempass = form.password.data
        hashedpass = generate_password_hash(tempass,method='pbkdf2:sha256', salt_length=8)
        new_user = User(
            email = email,
            name=form.name.data,
            password=hashedpass,
            role=form.role.data
        )
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for('login'))
    return render_template("register.html",form=form)


# TODO: Retrieve a user from the database based on their email. 
@app.route('/login',methods=["GET","POST"])
def login():
    form = LoginF()
    if form.validate_on_submit():
        email=form.email.data
        passwords=form.password.data
        user = db.session.execute(db.select(User).where(User.email == email)).scalar_one_or_none()
        if not user:
            flash("Invalid email")
            return render_template("login.html",form=form)
        
        elif check_password_hash(user.password, passwords):
            login_user(user)
            return redirect(url_for('get_all_posts'))
        else:
            flash("Invalid passwdord for user")
            return render_template("login.html",form=form)
    return render_template("login.html", form=form)


@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('get_all_posts'))


@app.route('/')
def get_all_posts():
    result = db.session.execute(db.select(BlogPost))
    posts = result.scalars().all()
    if current_user.is_authenticated:
        print(current_user.id)
        return render_template("index.html",all_posts=posts,current_user=current_user)
    print("is not auth")
    return render_template("index.html",all_posts=posts,current_user=current_user)


# TODO: Allow logged-in users to comment on posts
@app.route("/post/<int:post_id>", methods=["GET","POST"])
def show_post(post_id):
    form = CommentForm()
    if form.validate_on_submit():
        new_comment = Comment(
            text = form.body.data,
            user_id = current_user.id,
            post_id = post_id
            )
        db.session.add(new_comment)
        db.session.commit()
        return redirect(url_for('show_post', post_id=post_id))
    requested_post = db.get_or_404(BlogPost, post_id)
    requested_comm = requested_post.comments
    return render_template("post.html", post=requested_post,current_user=current_user, form=form, comments=requested_comm)


# TODO: Use a decorator so only an admin user can create a new post
@app.route("/new-post", methods=["GET", "POST"])
@login_required
@roles_req("admin","editor")
def add_new_post():
    form = CreatePostForm()
    if form.validate_on_submit():
        new_post = BlogPost(
            title=form.title.data,
            subtitle=form.subtitle.data,
            body=form.body.data,
            img_url=form.img_url.data,
            author=current_user,
            date=date.today().strftime("%B %d, %Y")
        )
        db.session.add(new_post)
        db.session.commit()
        return redirect(url_for("get_all_posts"))
    return render_template("make-post.html", form=form)


# TODO: Use a decorator so only an admin user can edit a post
@app.route("/edit-post/<int:post_id>", methods=["GET", "POST"])
@login_required
@roles_req("admin","editor")
def edit_post(post_id):
    post = db.get_or_404(BlogPost, post_id)
    edit_form = CreatePostForm(
            title=post.title,
            subtitle=post.subtitle,
            img_url=post.img_url,
            author=post.author,
            body=post.body)
    if current_user.id == post.author_id:
        if edit_form.validate_on_submit():
            post.title = edit_form.title.data
            post.subtitle = edit_form.subtitle.data
            post.img_url = edit_form.img_url.data
            post.author = current_user
            post.body = edit_form.body.data
            db.session.commit()
            return redirect(url_for("show_post", post_id=post.id))
            
        return render_template("make-post.html", form=edit_form, is_edit=True)
    abort(403)
    


# TODO: Use a decorator so only an admin user can delete a post
@app.route("/delete/<int:post_id>")
@login_required
def delete_post(post_id):
    post_to_delete = db.get_or_404(BlogPost, post_id)
    if current_user.id == post_to_delete.author_id:
        db.session.delete(post_to_delete)
        db.session.commit()
        return redirect(url_for('get_all_posts'))
    abort(403)

@app.route("/delete-comment/<int:comment_id>")
@login_required
def delete_comment(comment_id):
    comm_to_delete = db.get_or_404(Comment, comment_id)
    if current_user.id == comm_to_delete.user_id:
        post_id = comm_to_delete.post_id
        db.session.delete(comm_to_delete)
        db.session.commit()
        return redirect(url_for('show_post',post_id=post_id))
    abort(403)

@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/contact")
def contact():
    return render_template("contact.html")


if __name__ == "__main__":
    app.run(debug=True, port=5003)