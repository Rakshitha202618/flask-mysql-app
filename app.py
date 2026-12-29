import os
from flask import Flask, render_template, request, redirect, session, flash
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "mysecretkey123"

def get_db():
    return mysql.connector.connect(
        host="mysql-203b5597-grakshitharakshi-efef.l.aivencloud.com",
        port=26865,
        user="avnadmin",
        password=os.environ.get("DB_PASSWORD"),
        database="defaultdb",
        ssl_disabled=False
    )
@app.route('/')
def home():
    return redirect('/login')

@app.route('/signup', methods=['GET','POST'])
def signup():
    if request.method == 'POST':
        db=get_db(); cur=db.cursor()
        try:
            cur.execute("INSERT INTO users(name,email,password) VALUES(%s,%s,%s)",
                (request.form['name'],request.form['email'],
                 generate_password_hash(request.form['password'])))
            db.commit(); return redirect('/login')
        except:
            flash("Email already exists")
        finally:
            cur.close(); db.close()
    return render_template('signup.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        db=get_db(); cur=db.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE email=%s",(request.form['email'],))
        user=cur.fetchone(); cur.close(); db.close()
        if user and check_password_hash(user['password'],request.form['password']):
            session['user_id']=user['id']; session['name']=user['name']
            return redirect('/dashboard')
        flash("Wrong email or password")
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session: return redirect('/login')
    category=request.args.get('category',''); month=request.args.get('month','')
    db=get_db(); cur=db.cursor(dictionary=True)
    query="SELECT * FROM expenses WHERE user_id=%s"; params=[session['user_id']]
    if category:
        query+=" AND category=%s"; params.append(category)
    if month:
        query+=" AND DATE_FORMAT(date,'%Y-%m')=%s"; params.append(month)
    query+=" ORDER BY date DESC"
    cur.execute(query,params); expenses=cur.fetchall()
    cur.execute("SELECT SUM(amount) as total FROM expenses WHERE user_id=%s",(session['user_id'],))
    total=cur.fetchone()['total'] or 0
    cur.execute("SELECT SUM(amount) as monthly FROM expenses WHERE user_id=%s AND MONTH(date)=MONTH(CURDATE()) AND YEAR(date)=YEAR(CURDATE())",(session['user_id'],))
    monthly=cur.fetchone()['monthly'] or 0
    cur.execute("SELECT SUM(amount) as income FROM incomes WHERE user_id=%s",(session['user_id'],))
    income=cur.fetchone()['income'] or 0
    cur.execute("SELECT category,SUM(amount) as amt FROM expenses WHERE user_id=%s GROUP BY category",(session['user_id'],))
    chart=cur.fetchall(); cur.close(); db.close()
    return render_template('dashboard.html',expenses=expenses,total=total,
        monthly=monthly,income=income,balance=float(income)-float(total),
        name=session['name'],labels=[c['category'] for c in chart],
        values=[float(c['amt']) for c in chart],category=category,month=month)

@app.route('/add',methods=['GET','POST'])
def add():
    if 'user_id' not in session: return redirect('/login')
    if request.method=='POST':
        db=get_db(); cur=db.cursor()
        cur.execute("INSERT INTO expenses(user_id,title,amount,category,date) VALUES(%s,%s,%s,%s,%s)",
            (session['user_id'],request.form['title'],request.form['amount'],request.form['category'],request.form['date']))
        db.commit(); cur.close(); db.close(); return redirect('/dashboard')
    return render_template('add_expense.html')

@app.route('/add-income',methods=['GET','POST'])
def add_income():
    if 'user_id' not in session: return redirect('/login')
    if request.method=='POST':
        db=get_db(); cur=db.cursor()
        cur.execute("INSERT INTO incomes(user_id,title,amount,date) VALUES(%s,%s,%s,%s)",
            (session['user_id'],request.form['title'],request.form['amount'],request.form['date']))
        db.commit(); cur.close(); db.close(); return redirect('/dashboard')
    return render_template('add_income.html')

@app.route('/edit/<int:id>',methods=['GET','POST'])
def edit(id):
    if 'user_id' not in session: return redirect('/login')
    db=get_db(); cur=db.cursor(dictionary=True)
    if request.method=='POST':
        cur.execute("UPDATE expenses SET title=%s,amount=%s,category=%s,date=%s WHERE id=%s AND user_id=%s",
            (request.form['title'],request.form['amount'],request.form['category'],request.form['date'],id,session['user_id']))
        db.commit(); cur.close(); db.close(); return redirect('/dashboard')
    cur.execute("SELECT * FROM expenses WHERE id=%s AND user_id=%s",(id,session['user_id']))
    expense=cur.fetchone(); cur.close(); db.close()
    return render_template('edit_expense.html',expense=expense)

@app.route('/delete/<int:id>')
def delete(id):
    if 'user_id' not in session: return redirect('/login')
    db=get_db(); cur=db.cursor()
    cur.execute("DELETE FROM expenses WHERE id=%s AND user_id=%s",(id,session['user_id']))
    db.commit(); cur.close(); db.close(); return redirect('/dashboard')

@app.route('/logout')
def logout():
    session.clear(); return redirect('/login')

if __name__=='__main__':
    app.run(host='0.0.0.0', port=5000)