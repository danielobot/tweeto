from flask import Flask, render_template_string, request, redirect, session, jsonify
from flask_sqlalchemy import SQLAlchemy
import os

app = Flask(__name__)
app.secret_key = "clave_secreta"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True)
    password = db.Column(db.String(50))
    tweets = db.relationship("Tweet", backref="author")

class Tweet(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    content = db.Column(db.String(280))
    likes = db.relationship("Like", backref="tweet")

    def likes_count(self):
        return len(self.likes)

class Like(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    tweet_id = db.Column(db.Integer, db.ForeignKey("tweet.id"))

# Crear DB si no existe
with app.app_context():
    if not os.path.exists("database.db"):
        db.create_all()

# Templates
register_template = '''
<h2>Registro</h2>
<form method="POST">
  <input name="username" placeholder="Usuario" required>
  <input name="password" type="password" placeholder="Contraseña" required>
  <button type="submit">Registrar</button>
</form>
<a href="/login">Ir a login</a>
'''

login_template = '''
<h2>Login</h2>
<form method="POST">
  <input name="username" placeholder="Usuario" required>
  <input name="password" type="password" placeholder="Contraseña" required>
  <button type="submit">Entrar</button>
</form>
<a href="/register">Registrarse</a>
'''

feed_template = '''
<h2>Feed</h2>
<form id="tweet-form" method="POST" action="/tweet">
  <textarea name="content" maxlength="280" placeholder="¿Qué está pasando?" required></textarea>
  <button type="submit">Publicar</button>
</form>

<div id="chat-preview">
{% for tweet in tweets %}
<div class="tweet-preview" data-id="{{tweet.id}}">
  <strong>{{tweet.author.username}}</strong>: {{tweet.content}}
  <button class="like-btn">❤️ <span class="likes-count">{{tweet.likes_count()}}</span></button>
</div>
{% endfor %}
</div>

<a href="/logout">Cerrar sesión</a>

<script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
<script>
$(document).ready(function(){
  $(".like-btn").click(function(){
    let div = $(this).closest(".tweet-preview");
    let tweet_id = div.data("id");
    $.post("/like/"+tweet_id, function(data){
      div.find(".likes-count").text(data.likes);
    });
  });
});
</script>

<style>
body { font-family: Arial, sans-serif; margin: 20px; }
textarea { width: 100%; height: 60px; }
#chat-preview { margin-top: 20px; }
.tweet-preview { background: #f0f0f0; padding: 10px; margin-bottom: 10px; border-radius: 6px; }
button { cursor: pointer; }
</style>
'''

# Rutas
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        username = request.form["username"]
        password = request.form["password"]
        if User.query.filter_by(username=username).first():
            return "Usuario ya existe"
        db.session.add(User(username=username,password=password))
        db.session.commit()
        return redirect("/login")
    return render_template_string(register_template)

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        username = request.form["username"]
        password = request.form["password"]
        user = User.query.filter_by(username=username,password=password).first()
        if user:
            session["user_id"] = user.id
            return redirect("/feed")
        return "Usuario o contraseña incorrectos"
    return render_template_string(login_template)

@app.route("/logout")
def logout():
    session.pop("user_id", None)
    return redirect("/login")

@app.route("/feed")
def feed():
    if "user_id" not in session:
        return redirect("/login")
    tweets = Tweet.query.order_by(Tweet.id.desc()).all()
    return render_template_string(feed_template, tweets=tweets)

@app.route("/tweet", methods=["POST"])
def tweet():
    if "user_id" not in session:
        return redirect("/login")
    content = request.form["content"]
    if content.strip():
        db.session.add(Tweet(user_id=session["user_id"], content=content))
        db.session.commit()
    return redirect("/feed")

@app.route("/like/<int:tweet_id>", methods=["POST"])
def like(tweet_id):
    if "user_id" not in session:
        return jsonify({"error":"No autorizado"}),401
    user_id = session["user_id"]
    existing = Like.query.filter_by(user_id=user_id, tweet_id=tweet_id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify({"likes": Tweet.query.get(tweet_id).likes_count()})
    db.session.add(Like(user_id=user_id,tweet_id=tweet_id))
    db.session.commit()
    return jsonify({"likes": Tweet.query.get(tweet_id).likes_count()})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
