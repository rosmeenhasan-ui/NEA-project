from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
import hashlib
import os, json, uuid, glob
from datetime import datetime
from werkzeug.utils import secure_filename
import requests
from dotenv import load_dotenv

# Load environment variables
try:
    load_dotenv()
    UNSPLASH_ACCESS_KEY = os.getenv("UNSPLASH_ACCESS_KEY")
    # UNSPLASH_ACCESS_KEY loaded successfully
except Exception as e:
    print(f"Warning: Could not load .env file: {e}")
    UNSPLASH_ACCESS_KEY = None

app = Flask(__name__, static_folder='static', template_folder='templates')
app.secret_key = 'cookbook-nea-temporary-placeholder-key-i-guess'

app.config["UPLOAD_FOLDER"] = os.path.join("static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def ensure_schema():
    con = sqlite3.connect("cookbook.db")
    cur = con.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER,
            email TEXT UNIQUE NOT NULL,
            occupation TEXT,
            dish_choice TEXT,
            diets TEXT,
            bio TEXT,
            password_hash TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0,
            profile_pic_filename TEXT,
            banner_color TEXT DEFAULT '#2C6E49',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS recipes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            recipe_name TEXT NOT NULL,
            recipe_type TEXT NOT NULL,
            ingredients TEXT NOT NULL,
            prep_time INTEGER NOT NULL,
            instructions TEXT NOT NULL,
            image_filename TEXT,
            description TEXT,
            rating INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS recipe_votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            recipe_id INTEGER NOT NULL,
            vote INTEGER NOT NULL,
            UNIQUE(user_id, recipe_id),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (recipe_id) REFERENCES recipes(id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            recipe_id INTEGER NOT NULL,
            rating INTEGER NOT NULL,
            comment TEXT NOT NULL,
            parent_comment_id INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (recipe_id) REFERENCES recipes(id),
            FOREIGN KEY (parent_comment_id) REFERENCES comments(id)
        )
    """)
    
    try:
        cur.execute("ALTER TABLE comments ADD COLUMN parent_comment_id INTEGER")
    except sqlite3.OperationalError:
        pass
    
    try:
        cur.execute("ALTER TABLE users ADD COLUMN banner_color TEXT DEFAULT '#2C6E49'")
    except sqlite3.OperationalError:
        pass
    
    try:
        cur.execute("UPDATE users SET banner_color = '#2C6E49' WHERE banner_color IS NULL")
        con.commit()
    except Exception as e:
        print(f"Error updating banner colors: {e}")
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS comment_votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            comment_id INTEGER NOT NULL,
            vote INTEGER NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (comment_id) REFERENCES comments(id),
            UNIQUE(user_id, comment_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS forum_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            category TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            views INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS forum_replies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (post_id) REFERENCES forum_posts(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    con.commit()
    con.close()

ensure_schema()




@app.route('/')
def home():
    conn = sqlite3.connect('cookbook.db')
    c = conn.cursor()

    c.execute("""
        SELECT id, recipe_name, image_filename
        FROM recipes
        ORDER BY rating DESC, created_at DESC
        LIMIT 6
    """)
    recipe_rows = c.fetchall()
    
    top_recipes = []
    for recipe_row in recipe_rows:
        recipe_id = recipe_row[0]
        
        c.execute("""
            SELECT COUNT(*) FROM recipe_votes 
            WHERE recipe_id=? AND vote=1
        """, (recipe_id,))
        like_count = c.fetchone()[0] or 0
        
        c.execute("""
            SELECT AVG(rating), COUNT(*) FROM comments 
            WHERE recipe_id=? AND parent_comment_id IS NULL
        """, (recipe_id,))
        rating_data = c.fetchone()
        avg_star_rating = round(rating_data[0], 1) if rating_data[0] else None
        rating_count = rating_data[1] or 0
        
        top_recipes.append({
            "id": recipe_id,
            "name": recipe_row[1],
            "image": recipe_row[2] if recipe_row[2] else "default-recipe.svg",
            "likes": like_count,
            "stars": avg_star_rating,
            "rating_count": rating_count
        })
    
    conn.close()

    return render_template('home.html', top_recipes=top_recipes)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        age = request.form.get('age')
        email = request.form.get('email')
        password = request.form.get('password')
        occupation = request.form.get('occupation')
        dish_choice = request.form.get('dish-choice')
        diets = request.form.getlist('diet[]')
        bio = request.form.get('bio')

        if not all([name, age, email, password]):
            flash("Please fill in all required fields.")
            return redirect(url_for('register'))

        password_hash = hashlib.sha256(password.encode()).hexdigest()
        diet_string = ', '.join(diets)

        try:
            conn = sqlite3.connect('cookbook.db')
            c = conn.cursor()
            c.execute('''
                INSERT INTO users (name, age, email, occupation, dish_choice, diets, bio, password_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (name, age, email, occupation, dish_choice, diet_string, bio, password_hash))
            conn.commit()
            conn.close()
            flash("Registration successful! Please log in.")
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash("That email is already registered.")
            return redirect(url_for('register'))
        except Exception as e:
            flash(f"An error occurred: {str(e)}")
            return redirect(url_for('register'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password_hash = hashlib.sha256(request.form['password'].encode()).hexdigest()

        conn = sqlite3.connect('cookbook.db')
        c = conn.cursor()
        c.execute('SELECT id, name, email FROM users WHERE email=? AND password_hash=?', (email, password_hash))
        row = c.fetchone()
        conn.close()

        if row:
            session['user_id'] = row[0]
            session['user_name'] = row[1]
            session['user_email'] = row[2]
            flash("Logged in successfully.")
            return redirect(url_for('home'))
        flash("Invalid email or password.")
        return redirect(url_for('login'))

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for('home'))


def _handle_upload_recipe():
    if "user_id" not in session:
        flash("You must be logged in to upload a recipe.")
        return redirect(url_for("login"))

    if request.method == "POST":
        recipe_name  = (request.form.get("recipe_name") or "").strip()
        recipe_type  = (request.form.get("recipe_type") or "").strip()
        
        ingredient_amounts = request.form.getlist("ingredient_amounts[]")
        ingredient_units = request.form.getlist("ingredient_units[]")
        ingredient_names = request.form.getlist("ingredient_names[]")
        
        ingredients = []
        for i in range(len(ingredient_amounts)):
            amount = ingredient_amounts[i].strip()
            unit = ingredient_units[i].strip()
            name = ingredient_names[i].strip()
            
            if amount and name:
                ingredient = amount
                if unit:
                    ingredient += f" {unit}"
                ingredient += f" {name}"
                ingredients.append(ingredient)
        
        prep_time    = (request.form.get("prep_time") or "").strip()
        instructions = (request.form.get("instructions") or "").strip()
        description = (request.form.get("description") or "").strip()

        if not (recipe_name and recipe_type and ingredients and prep_time and instructions and description):
            flash("All fields are required including image and description.")
            return redirect(url_for("upload_recipe"))

        try:
            prep_time_int = int(prep_time)
        except ValueError:
            flash("Prep time must be a number.")
            return redirect(url_for("upload_recipe"))

        image_file = request.files.get("image")
        saved_name = None
        
        if not image_file:
            flash("An image is required. Please upload an image or select one from Unsplash.")
            return redirect(url_for("upload_recipe"))
        
        if image_file.filename and allowed_file(image_file.filename):
            unique = uuid.uuid4().hex
            safe = secure_filename(image_file.filename)
            saved_name = f"{unique}_{safe}"
            image_path = os.path.join(app.config["UPLOAD_FOLDER"], saved_name)
            image_file.save(image_path)
        elif image_file.content_type and image_file.content_type.startswith('image/'):
            unique = uuid.uuid4().hex
            file_extension = image_file.content_type.split('/')[-1]
            if file_extension not in ['jpeg', 'jpg', 'png', 'gif']:
                file_extension = 'jpg'
            saved_name = f"{unique}_search_image.{file_extension}"
            image_path = os.path.join(app.config["UPLOAD_FOLDER"], saved_name)
            image_file.save(image_path)
        else:
            flash("Invalid image file. Please upload a valid image or select one from Unsplash.")
            return redirect(url_for("upload_recipe"))
        
        if not saved_name:
            flash("Failed to save image. Please try again.")
            return redirect(url_for("upload_recipe"))

        con = sqlite3.connect("cookbook.db")
        cur = con.cursor()
        cur.execute("""
            INSERT INTO recipes
              (user_id, recipe_name, recipe_type, ingredients, prep_time, instructions, image_filename, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            recipe_name,
            recipe_type,
            json.dumps([s.strip() for s in ingredients if s.strip()]),
            prep_time_int,
            instructions,
            saved_name,
            description
        ))
        con.commit()
        con.close()

        flash("Recipe uploaded successfully!")
        return redirect(url_for("home"))

    return render_template("recipe-upload.html")


@app.route("/recipe-upload", methods=["GET", "POST"])
def upload_recipe():
    return _handle_upload_recipe()


@app.route("/upload-recipe", methods=["GET", "POST"])
def upload_recipe_alias():
    return _handle_upload_recipe()


@app.route('/discover')
def discover():
    conn = sqlite3.connect('cookbook.db')
    c = conn.cursor()
    
    c.execute("""
        SELECT recipes.id, recipes.recipe_name, recipes.image_filename,
               recipes.recipe_type, recipes.prep_time,
               users.id, users.name
        FROM recipes
        JOIN users ON recipes.user_id = users.id
        ORDER BY recipes.id DESC
    """)
    recipe_rows = c.fetchall()
    
    recipes = []
    for recipe_row in recipe_rows:
        recipe_id = recipe_row[0]
        
        c.execute("""
            SELECT COUNT(*) FROM recipe_votes 
            WHERE recipe_id=? AND vote=1
        """, (recipe_id,))
        like_count = c.fetchone()[0] or 0
        
        c.execute("""
            SELECT AVG(rating), COUNT(*) FROM comments 
            WHERE recipe_id=? AND parent_comment_id IS NULL
        """, (recipe_id,))
        rating_data = c.fetchone()
        avg_star_rating = round(rating_data[0], 1) if rating_data[0] else None
        rating_count = rating_data[1] or 0
        
        recipes.append({
            'id': recipe_id,
            'name': recipe_row[1],
            'image': recipe_row[2],
            'type': recipe_row[3],
            'prep_time': recipe_row[4],
            'user_id': recipe_row[5],
            'username': recipe_row[6],
            'likes': like_count,
            'stars': avg_star_rating,
            'rating_count': rating_count
        })
    
    conn.close()

    return render_template('discover.html', recipes=recipes)



@app.route('/admin/clear-recipes')
def clear_recipes():
    if "user_id" not in session:
        flash("You must be logged in.")
        return redirect(url_for('login'))

    conn = sqlite3.connect('cookbook.db')
    c = conn.cursor()
    c.execute("SELECT is_admin FROM users WHERE id=?", (session["user_id"],))
    row = c.fetchone()
    conn.close()

    if not row or row[0] != 1:
        flash("Access denied. Admins only.")
        return redirect(url_for('home'))

    conn = sqlite3.connect('cookbook.db', timeout=5)
    c = conn.cursor()
    c.execute("DELETE FROM recipes")
    conn.commit()
    conn.close()

    upload_folder = app.config["UPLOAD_FOLDER"]
    for file_path in glob.glob(os.path.join(upload_folder, "*")):
        try:
            os.remove(file_path)
        except OSError:
            pass

    flash("All recipes and uploaded images have been cleared.")
    return redirect(url_for('home'))


@app.route('/recipe/<int:recipe_id>')
def recipe_detail(recipe_id):
    conn = sqlite3.connect('cookbook.db')
    c = conn.cursor()
    c.execute("""
        SELECT recipes.id, recipes.recipe_name, recipes.recipe_type, recipes.ingredients,
            recipes.prep_time, recipes.instructions, recipes.image_filename,
            users.id, users.name, recipes.description, recipes.rating
        FROM recipes
        JOIN users ON recipes.user_id = users.id
        WHERE recipes.id = ?
    """, (recipe_id,))
    row = c.fetchone()
    conn.close()

    if not row:
        flash("Recipe not found.")
        return redirect(url_for('discover'))

    # Safely parse ingredients JSON
    try:
        ingredients = json.loads(row[3]) if row[3] else []
    except (json.JSONDecodeError, TypeError):
        # If JSON parsing fails, treat as empty list
        ingredients = []
    
    recipe = {
        "id": row[0],
        "name": row[1],
        "type": row[2],
        "ingredients": ingredients,
        "prep_time": row[4],
        "instructions": row[5],
        "image": row[6],
        "user_id": row[7],
        "author": row[8],
        "description": row[9],
        "rating": row[10]
    }

    conn = sqlite3.connect('cookbook.db')
    c = conn.cursor()
    c.execute("""
        SELECT comments.id, comments.user_id, comments.rating, comments.comment, 
               comments.created_at, users.name, users.profile_pic_filename
        FROM comments
        JOIN users ON comments.user_id = users.id
        WHERE comments.recipe_id = ? AND comments.parent_comment_id IS NULL
        ORDER BY comments.created_at DESC
    """, (recipe_id,))
    comments_data = c.fetchall()
    
    comments = []
    for row in comments_data:
        created_at_str = row[4]
        if created_at_str:
            try:
                created_at = datetime.strptime(created_at_str, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                created_at = datetime.now()
        else:
            created_at = datetime.now()
        
        c.execute("""
            SELECT 
                SUM(CASE WHEN vote = 1 THEN 1 ELSE 0 END) as like_count,
                SUM(CASE WHEN vote = -1 THEN 1 ELSE 0 END) as dislike_count
            FROM comment_votes WHERE comment_id = ?
        """, (row[0],))
        vote_counts = c.fetchone()
        
        user_vote = None
        if "user_id" in session:
            c.execute("SELECT vote FROM comment_votes WHERE user_id=? AND comment_id=?", (session["user_id"], row[0]))
            vote_row = c.fetchone()
            if vote_row:
                user_vote = vote_row[0]
        
        is_author = row[1] == recipe["user_id"]
        
        c.execute("""
            SELECT comments.id, comments.user_id, comments.comment, 
                   comments.created_at, users.name, users.profile_pic_filename
            FROM comments
            JOIN users ON comments.user_id = users.id
            WHERE comments.parent_comment_id = ?
            ORDER BY comments.created_at ASC
        """, (row[0],))
        replies_data = c.fetchall()
        
        replies = []
        for reply_row in replies_data:
            reply_created_at_str = reply_row[3]
            if reply_created_at_str:
                try:
                    reply_created_at = datetime.strptime(reply_created_at_str, '%Y-%m-%d %H:%M:%S')
                except ValueError:
                    reply_created_at = datetime.now()
            else:
                reply_created_at = datetime.now()
            
            reply_is_author = reply_row[1] == recipe["user_id"]
            
            replies.append({
                "id": reply_row[0],
                "user_id": reply_row[1],
                "comment": reply_row[2],
                "created_at": reply_created_at,
                "username": reply_row[4],
                "profile_pic": reply_row[5] if reply_row[5] else None,
                "is_author": reply_is_author
            })
            
        comments.append({
            "id": row[0],
            "user_id": row[1],
            "rating": row[2],
            "comment": row[3],
            "created_at": created_at,
            "username": row[5],
            "profile_pic": row[6] if row[6] else None,
            "like_count": vote_counts[0] or 0,
            "dislike_count": vote_counts[1] or 0,
            "user_vote": user_vote,
            "is_author": is_author,
            "replies": replies
        })
    
    conn.close()

    current_user_profile_pic = None
    user_vote_status = None
    if "user_id" in session:
        conn = sqlite3.connect('cookbook.db')
        c = conn.cursor()
        c.execute("SELECT profile_pic_filename FROM users WHERE id=?", (session["user_id"],))
        row = c.fetchone()
        if row and row[0]:
            current_user_profile_pic = row[0]
        
        c.execute("SELECT vote FROM recipe_votes WHERE user_id=? AND recipe_id=?", (session["user_id"], recipe_id))
        vote_row = c.fetchone()
        if vote_row:
            user_vote_status = vote_row[0]
        conn.close()

    return render_template('recipe.html', recipe=recipe, comments=comments, current_user_profile_pic=current_user_profile_pic, user_vote_status=user_vote_status)


@app.route('/add-comment/<int:recipe_id>', methods=['POST'])
def add_comment(recipe_id):
    if "user_id" not in session:
        flash("You must be logged in to leave a comment.")
        return redirect(url_for('login'))
    
    rating = request.form.get('rating')
    comment_text = request.form.get('comment')
    parent_comment_id = request.form.get('parent_comment_id')
    
    if not comment_text:
        flash("Comment text is required.")
        return redirect(url_for('recipe_detail', recipe_id=recipe_id))
    
    if not parent_comment_id and not rating:
        flash("Rating is required for top-level comments.")
        return redirect(url_for('recipe_detail', recipe_id=recipe_id))
    
    rating_int = None
    if rating:
        try:
            rating_int = int(rating)
            if rating_int < 1 or rating_int > 5:
                flash("Rating must be between 1 and 5 stars.")
                return redirect(url_for('recipe_detail', recipe_id=recipe_id))
        except ValueError:
            flash("Invalid rating.")
            return redirect(url_for('recipe_detail', recipe_id=recipe_id))
    
    conn = sqlite3.connect('cookbook.db')
    c = conn.cursor()
    
    if parent_comment_id:
        rating_int = 0
    
    c.execute("""
        INSERT INTO comments (user_id, recipe_id, rating, comment, parent_comment_id)
        VALUES (?, ?, ?, ?, ?)
    """, (session['user_id'], recipe_id, rating_int, comment_text.strip(), parent_comment_id))
    conn.commit()
    conn.close()
    
    if parent_comment_id:
        flash("Reply added successfully!")
    else:
        flash("Comment added successfully!")
    return redirect(url_for('recipe_detail', recipe_id=recipe_id))


@app.route('/delete-comment/<int:comment_id>', methods=['POST'])
def delete_comment(comment_id):
    if "user_id" not in session:
        flash("You must be logged in to delete comments.")
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('cookbook.db')
    c = conn.cursor()
    
    # Check if comment belongs to user
    c.execute("SELECT user_id, recipe_id FROM comments WHERE id=?", (comment_id,))
    comment_data = c.fetchone()
    
    if not comment_data or comment_data[0] != session['user_id']:
        flash("You can only delete your own comments.")
        conn.close()
        return redirect(url_for('discover'))
    
    # Delete comment
    c.execute("DELETE FROM comments WHERE id=?", (comment_id,))
    conn.commit()
    conn.close()
    
    flash("Comment deleted successfully!")
    return redirect(url_for('recipe_detail', recipe_id=comment_data[1]))


@app.route('/vote-comment/<int:comment_id>', methods=['POST'])
def vote_comment(comment_id):
    if "user_id" not in session:
        flash("You must be logged in to vote on comments.")
        return redirect(url_for('login'))
    
    vote = request.form.get('vote')
    if vote not in ['1', '-1']:
        flash("Invalid vote.")
        return redirect(url_for('discover'))
    
    vote_int = int(vote)
    
    conn = sqlite3.connect('cookbook.db')
    c = conn.cursor()
    
    # Get recipe_id for redirect
    c.execute("SELECT recipe_id FROM comments WHERE id=?", (comment_id,))
    recipe_data = c.fetchone()
    if not recipe_data:
        flash("Comment not found.")
        conn.close()
        return redirect(url_for('discover'))
    
    recipe_id = recipe_data[0]
    
    # Check if user already voted
    c.execute("SELECT vote FROM comment_votes WHERE user_id=? AND comment_id=?", (session['user_id'], comment_id))
    existing_vote = c.fetchone()
    
    if existing_vote:
        if existing_vote[0] == vote_int:
            c.execute("DELETE FROM comment_votes WHERE user_id=? AND comment_id=?", (session['user_id'], comment_id))
        else:
            c.execute("UPDATE comment_votes SET vote=? WHERE user_id=? AND comment_id=?", (vote_int, session['user_id'], comment_id))
    else:
        c.execute("INSERT INTO comment_votes (user_id, comment_id, vote) VALUES (?, ?, ?)", (session['user_id'], comment_id, vote_int))
    
    conn.commit()
    conn.close()
    
    return redirect(url_for('recipe_detail', recipe_id=recipe_id))




@app.route('/surprise-me')
def random_recipe():
    conn = sqlite3.connect('cookbook.db')
    c = conn.cursor()
    c.execute("SELECT id FROM recipes ORDER BY RANDOM() LIMIT 1")
    row = c.fetchone()
    conn.close()

    if not row:
        flash("No recipes available.")
        return redirect(url_for('discover'))

    return redirect(url_for('recipe_detail', recipe_id=row[0]))


@app.route('/recipe/<int:recipe_id>/vote/<action>', methods=['POST'])
def vote_recipe(recipe_id, action):
    if "user_id" not in session:
        flash("You must be logged in to vote.")
        return redirect(url_for("login"))

    user_id = session["user_id"]

    if action == "up":
        vote_value = 1
    elif action == "down":
        vote_value = -1
    else:
        flash("Invalid vote action.")
        return redirect(url_for("recipe_detail", recipe_id=recipe_id))

    conn = sqlite3.connect("cookbook.db")
    c = conn.cursor()

    c.execute("SELECT vote FROM recipe_votes WHERE user_id=? AND recipe_id=?", (user_id, recipe_id))
    existing_vote = c.fetchone()

    if existing_vote:
        if existing_vote[0] == vote_value:
            c.execute("DELETE FROM recipe_votes WHERE user_id=? AND recipe_id=?", (user_id, recipe_id))
            c.execute("UPDATE recipes SET rating = rating - ? WHERE id=?", (vote_value, recipe_id))
            flash("Your vote was removed.")
        else:
            old_vote = existing_vote[0]
            c.execute("UPDATE recipe_votes SET vote=? WHERE user_id=? AND recipe_id=?", (vote_value, user_id, recipe_id))
            c.execute("UPDATE recipes SET rating = rating - ? + ? WHERE id=?", (old_vote, vote_value, recipe_id))
            flash("Your vote was updated.")
    else:
        c.execute("INSERT INTO recipe_votes (user_id, recipe_id, vote) VALUES (?, ?, ?)", (user_id, recipe_id, vote_value))
        c.execute("UPDATE recipes SET rating = rating + ? WHERE id=?", (vote_value, recipe_id))
        flash("Your vote was recorded.")

    conn.commit()
    conn.close()

    return redirect(url_for("recipe_detail", recipe_id=recipe_id))


@app.route('/my-kitchen')
def my_kitchen():
    if "user_id" not in session:
        flash("You must be logged in to view your kitchen.")
        return redirect(url_for("login"))

    conn = sqlite3.connect("cookbook.db")
    c = conn.cursor()

    c.execute("SELECT name, profile_pic_filename, bio, banner_color FROM users WHERE id=?", (session["user_id"],))
    user = c.fetchone()

    c.execute("""
        SELECT id, recipe_name, image_filename
        FROM recipes WHERE user_id=?
        ORDER BY created_at DESC
    """, (session["user_id"],))
    recipe_rows = c.fetchall()
    
    recipes = []
    for recipe_row in recipe_rows:
        recipe_id = recipe_row[0]
        
        c.execute("""
            SELECT COUNT(*) FROM recipe_votes 
            WHERE recipe_id=? AND vote=1
        """, (recipe_id,))
        like_count = c.fetchone()[0] or 0
        
        c.execute("""
            SELECT AVG(rating), COUNT(*) FROM comments 
            WHERE recipe_id=? AND parent_comment_id IS NULL
        """, (recipe_id,))
        rating_data = c.fetchone()
        avg_star_rating = round(rating_data[0], 1) if rating_data[0] else None
        rating_count = rating_data[1] or 0
        
        recipes.append({
            'id': recipe_row[0],
            'name': recipe_row[1],
            'image': recipe_row[2],
            'likes': like_count,
            'stars': avg_star_rating,
            'rating_count': rating_count
        })
    
    conn.close()

    return render_template("my-kitchen.html", user=user, recipes=recipes)


@app.route("/upload_profile_pic", methods=["POST"])
def upload_profile_pic():
    if "user_id" not in session:
        flash("Login first.")
        return redirect(url_for("login"))

    file = request.files.get("profile_pic")
    if file and allowed_file(file.filename):
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        if file_size > 2 * 1024 * 1024:
            flash("Profile picture must be under 2MB.")
            return redirect(url_for("my_kitchen"))

        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        file.save(filepath)

        conn = sqlite3.connect("cookbook.db")
        c = conn.cursor()
        c.execute("UPDATE users SET profile_pic_filename = ? WHERE id = ?", (filename, session["user_id"]))
        conn.commit()
        conn.close()

        flash("Profile picture updated successfully!")
    return redirect(url_for("my_kitchen"))


@app.route("/update_bio", methods=["POST"])
def update_bio():
    if "user_id" not in session:
        flash("Login first.")
        return redirect(url_for("login"))
    
    new_bio = request.form.get("bio", "").strip()
    
    conn = sqlite3.connect("cookbook.db")
    c = conn.cursor()
    c.execute("UPDATE users SET bio = ? WHERE id = ?", (new_bio, session["user_id"]))
    conn.commit()
    conn.close()
    
    flash("Bio updated successfully!")
    return redirect(url_for("my_kitchen"))


@app.route("/update_banner_color", methods=["POST"])
def update_banner_color():
    if "user_id" not in session:
        flash("Login first.")
        return redirect(url_for("login"))
    
    banner_color = request.form.get("banner_color", "").strip()
    
    # Validate hex color
    if not banner_color.startswith('#') or len(banner_color) != 7:
        flash("Invalid color format. Please use a valid hex color (e.g., #2C6E49).")
        return redirect(url_for("my_kitchen"))
    
    conn = sqlite3.connect("cookbook.db")
    c = conn.cursor()
    c.execute("UPDATE users SET banner_color = ? WHERE id = ?", (banner_color, session["user_id"]))
    conn.commit()
    conn.close()
    
    flash("Banner color updated successfully!")
    return redirect(url_for("my_kitchen"))


@app.route('/edit-recipe/<int:recipe_id>')
def edit_recipe(recipe_id):
    if "user_id" not in session:
        flash("You must be logged in to edit recipes.")
        return redirect(url_for("login"))
    
    conn = sqlite3.connect("cookbook.db")
    c = conn.cursor()
    
    c.execute("SELECT user_id FROM recipes WHERE id=?", (recipe_id,))
    recipe_owner = c.fetchone()
    
    if not recipe_owner or recipe_owner[0] != session["user_id"]:
        flash("You can only edit your own recipes.")
        conn.close()
        return redirect(url_for("my_kitchen"))
    
    c.execute("""
        SELECT recipe_name, recipe_type, ingredients, prep_time, instructions, 
               image_filename, description
        FROM recipes WHERE id=?
    """, (recipe_id,))
    recipe_data = c.fetchone()
    conn.close()
    
    if not recipe_data:
        flash("Recipe not found.")
        return redirect(url_for("my_kitchen"))
    
    # Safely parse ingredients JSON
    try:
        ingredients = json.loads(recipe_data[2]) if recipe_data[2] else []
    except (json.JSONDecodeError, TypeError):
        # If JSON parsing fails, treat as empty list
        ingredients = []
    
    recipe = {
        "id": recipe_id,
        "name": recipe_data[0],
        "type": recipe_data[1],
        "ingredients": ingredients,
        "prep_time": recipe_data[3],
        "instructions": recipe_data[4],
        "image": recipe_data[5],
        "description": recipe_data[6]
    }
    
    return render_template("edit-recipe.html", recipe=recipe)


@app.route('/update-recipe/<int:recipe_id>', methods=['POST'])
def update_recipe(recipe_id):
    if "user_id" not in session:
        flash("You must be logged in to edit recipes.")
        return redirect(url_for("login"))
    
    conn = sqlite3.connect("cookbook.db")
    c = conn.cursor()
    
    c.execute("SELECT user_id FROM recipes WHERE id=?", (recipe_id,))
    recipe_owner = c.fetchone()
    
    if not recipe_owner or recipe_owner[0] != session["user_id"]:
        flash("You can only edit your own recipes.")
        conn.close()
        return redirect(url_for("my_kitchen"))
    
    recipe_name = request.form.get("recipe_name", "").strip()
    recipe_type = request.form.get("recipe_type", "").strip()
    
    ingredient_amounts = request.form.getlist("ingredient_amounts[]")
    ingredient_units = request.form.getlist("ingredient_units[]")
    ingredient_names = request.form.getlist("ingredient_names[]")
    
    ingredients = []
    for i in range(len(ingredient_amounts)):
        amount = ingredient_amounts[i].strip()
        unit = ingredient_units[i].strip()
        name = ingredient_names[i].strip()
        
        if amount and name:
            ingredient = amount
            if unit:
                ingredient += f" {unit}"
            ingredient += f" {name}"
            ingredients.append(ingredient)
    
    prep_time = request.form.get("prep_time", "").strip()
    instructions = request.form.get("instructions", "").strip()
    description = request.form.get("description", "").strip()
    
    if not (recipe_name and recipe_type and ingredients and prep_time and instructions):
        flash("All fields except image are required.")
        conn.close()
        return redirect(url_for("edit_recipe", recipe_id=recipe_id))
    
    try:
        prep_time_int = int(prep_time)
    except ValueError:
        flash("Prep time must be a number.")
        conn.close()
        return redirect(url_for("edit_recipe", recipe_id=recipe_id))
    
    image_file = request.files.get("image")
    saved_name = None
    
    if image_file and image_file.filename and allowed_file(image_file.filename):
        unique = uuid.uuid4().hex
        safe = secure_filename(image_file.filename)
        saved_name = f"{unique}_{safe}"
        image_path = os.path.join(app.config["UPLOAD_FOLDER"], saved_name)
        image_file.save(image_path)
    elif image_file and image_file.content_type and image_file.content_type.startswith('image/'):
        # Handle images from search (might not have proper filename)
        unique = uuid.uuid4().hex
        file_extension = image_file.content_type.split('/')[-1]
        if file_extension not in ['jpeg', 'jpg', 'png', 'gif']:
            file_extension = 'jpg'  # Default to jpg
        saved_name = f"{unique}_search_image.{file_extension}"
        image_path = os.path.join(app.config["UPLOAD_FOLDER"], saved_name)
        image_file.save(image_path)
    
    if saved_name:
        c.execute("""
            UPDATE recipes SET recipe_name=?, recipe_type=?, ingredients=?, 
                             prep_time=?, instructions=?, image_filename=?, description=?
            WHERE id=?
        """, (recipe_name, recipe_type, json.dumps([s.strip() for s in ingredients if s.strip()]),
              prep_time_int, instructions, saved_name, description, recipe_id))
    else:
        c.execute("""
            UPDATE recipes SET recipe_name=?, recipe_type=?, ingredients=?, 
                             prep_time=?, instructions=?, description=?
            WHERE id=?
        """, (recipe_name, recipe_type, json.dumps([s.strip() for s in ingredients if s.strip()]),
              prep_time_int, instructions, description, recipe_id))
    
    conn.commit()
    conn.close()
    
    flash("Recipe updated successfully!")
    return redirect(url_for("my_kitchen"))


@app.route('/delete-recipe/<int:recipe_id>', methods=['POST'])
def delete_recipe(recipe_id):
    if "user_id" not in session:
        flash("You must be logged in to delete recipes.")
        return redirect(url_for("login"))
    
    conn = sqlite3.connect("cookbook.db")
    c = conn.cursor()
    
    c.execute("SELECT user_id, image_filename FROM recipes WHERE id=?", (recipe_id,))
    recipe_data = c.fetchone()
    
    if not recipe_data or recipe_data[0] != session["user_id"]:
        flash("You can only delete your own recipes.")
        conn.close()
        return redirect(url_for("my_kitchen"))
    
    c.execute("DELETE FROM recipe_votes WHERE recipe_id=?", (recipe_id,))
    c.execute("DELETE FROM comments WHERE recipe_id=?", (recipe_id,))
    
    c.execute("DELETE FROM recipes WHERE id=?", (recipe_id,))
    
    if recipe_data[1]:
        try:
            os.remove(os.path.join(app.config["UPLOAD_FOLDER"], recipe_data[1]))
        except FileNotFoundError:
            pass
    
    conn.commit()
    conn.close()
    
    flash("Recipe deleted successfully!")
    return redirect(url_for("my_kitchen"))



@app.route('/kitchen/<int:user_id>')
def view_kitchen(user_id):
    conn = sqlite3.connect("cookbook.db")
    c = conn.cursor()

    c.execute("SELECT name, profile_pic_filename, bio, banner_color FROM users WHERE id=?", (user_id,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        flash("User not found.")
        return redirect(url_for("discover"))

    c.execute("""
        SELECT id, recipe_name, image_filename
        FROM recipes WHERE user_id=?
        ORDER BY created_at DESC
    """, (user_id,))
    recipe_rows = c.fetchall()
    
    recipes = []
    for recipe_row in recipe_rows:
        recipe_id = recipe_row[0]
        
        c.execute("""
            SELECT COUNT(*) FROM recipe_votes 
            WHERE recipe_id=? AND vote=1
        """, (recipe_id,))
        like_count = c.fetchone()[0] or 0
        
        c.execute("""
            SELECT AVG(rating), COUNT(*) FROM comments 
            WHERE recipe_id=? AND parent_comment_id IS NULL
        """, (recipe_id,))
        rating_data = c.fetchone()
        avg_star_rating = round(rating_data[0], 1) if rating_data[0] else None
        rating_count = rating_data[1] or 0
        
        recipes.append({
            'id': recipe_row[0],
            'name': recipe_row[1],
            'image': recipe_row[2],
            'likes': like_count,
            'stars': avg_star_rating,
            'rating_count': rating_count
        })
    
    conn.close()

    return render_template("view-kitchen.html", user=user, recipes=recipes)


@app.route('/forum')
def forum():
    conn = sqlite3.connect('cookbook.db')
    c = conn.cursor()
    
    c.execute("""
        SELECT fp.id, fp.title, fp.content, fp.category, fp.created_at, fp.views,
               u.name, u.id as user_id,
               COUNT(fr.id) as reply_count
        FROM forum_posts fp
        JOIN users u ON fp.user_id = u.id
        LEFT JOIN forum_replies fr ON fp.id = fr.post_id
        GROUP BY fp.id
        ORDER BY fp.created_at DESC
    """)
    posts = c.fetchall()
    conn.close()
    
    return render_template('forum.html', posts=posts)

@app.route('/forum/create_post', methods=['POST'])
def create_post():
    if "user_id" not in session:
        flash("You must be logged in to create a post.")
        return redirect(url_for('forum'))
    
    title = request.form.get('title', '').strip()
    content = request.form.get('content', '').strip()
    category = request.form.get('category', 'General').strip()
    
    if not title or not content:
        flash("Title and content are required.")
        return redirect(url_for('forum'))
    
    conn = sqlite3.connect('cookbook.db')
    c = conn.cursor()
    c.execute("""
        INSERT INTO forum_posts (user_id, title, content, category)
        VALUES (?, ?, ?, ?)
    """, (session['user_id'], title, content, category))
    conn.commit()
    conn.close()
    
    flash("Post created successfully!")
    return redirect(url_for('forum'))

@app.route('/forum/post/<int:post_id>')
def forum_post(post_id):
    conn = sqlite3.connect('cookbook.db')
    c = conn.cursor()
    
    c.execute("""
        SELECT fp.id, fp.title, fp.content, fp.category, fp.created_at, fp.views,
               u.name, u.id as user_id
        FROM forum_posts fp
        JOIN users u ON fp.user_id = u.id
        WHERE fp.id = ?
    """, (post_id,))
    post = c.fetchone()
    
    if not post:
        flash("Post not found.")
        return redirect(url_for('forum'))
    
    c.execute("UPDATE forum_posts SET views = views + 1 WHERE id = ?", (post_id,))
    conn.commit()
    
    c.execute("""
        SELECT fr.id, fr.content, fr.created_at,
               u.name, u.id as user_id
        FROM forum_replies fr
        JOIN users u ON fr.user_id = u.id
        WHERE fr.post_id = ?
        ORDER BY fr.created_at ASC
    """, (post_id,))
    replies = c.fetchall()
    conn.close()
    
    return render_template('forum-post.html', post=post, replies=replies)

@app.route('/forum/post/<int:post_id>/reply', methods=['POST'])
def add_forum_reply(post_id):
    if "user_id" not in session:
        flash("You must be logged in to reply.")
        return redirect(url_for('forum_post', post_id=post_id))
    
    content = request.form.get('content', '').strip()
    
    if not content:
        flash("Reply content is required.")
        return redirect(url_for('forum_post', post_id=post_id))
    
    conn = sqlite3.connect('cookbook.db')
    c = conn.cursor()
    c.execute("""
        INSERT INTO forum_replies (post_id, user_id, content)
        VALUES (?, ?, ?)
    """, (post_id, session['user_id'], content))
    conn.commit()
    conn.close()
    
    flash("Reply posted successfully!")
    return redirect(url_for('forum_post', post_id=post_id))

@app.route('/forum/post/<int:post_id>/delete', methods=['POST'])
def delete_forum_post(post_id):
    if "user_id" not in session:
        flash("You must be logged in to delete posts.")
        return redirect(url_for('forum'))
    
    conn = sqlite3.connect('cookbook.db')
    c = conn.cursor()
    
    c.execute("SELECT user_id FROM forum_posts WHERE id = ?", (post_id,))
    post = c.fetchone()
    
    if not post:
        flash("Post not found.")
        conn.close()
        return redirect(url_for('forum'))
    
    if post[0] != session['user_id']:
        flash("You can only delete your own posts.")
        conn.close()
        return redirect(url_for('forum_post', post_id=post_id))
    
    c.execute("DELETE FROM forum_replies WHERE post_id = ?", (post_id,))
    c.execute("DELETE FROM forum_posts WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()
    
    flash("Post deleted successfully!")
    return redirect(url_for('forum'))

@app.route('/api/search_images')
def search_images():
    """
    Searches Unsplash for food or recipe images.
    Example: /api/search_images?q=pasta
    """
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({'error': 'No search query provided'}), 400

    if not UNSPLASH_ACCESS_KEY or UNSPLASH_ACCESS_KEY == 'your_access_key_here':
        return jsonify({'error': 'Unsplash API key not configured. Please add your API key to the .env file.'}), 503

    try:
        url = "https://api.unsplash.com/search/photos"
        params = {
            'query': query + " food recipe",  # improves relevance
            'per_page': 6,
            'orientation': 'landscape',
            'client_id': UNSPLASH_ACCESS_KEY
        }

        response = requests.get(url, params=params)
        if response.status_code != 200:
            return jsonify({'error': f'Unsplash API error: {response.status_code}'}), response.status_code

        data = response.json()
        images = [
            {
                'title': img.get('alt_description') or 'Image',
                'link': img['urls']['regular'],
                'thumbnail': img['urls']['small'],
                'author': img['user']['name']
            }
            for img in data.get('results', [])
        ]

        if not images:
            return jsonify({'error': 'No images found'}), 404

        return jsonify({'images': images})

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
