from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3

app = Flask(__name__)
app.secret_key = 'mi_clave_secreta_super_segura'
DB_FILE = 'buzon.db'

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # TABLA 1: Las quejas principales
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reportes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            categoria TEXT NOT NULL,
            texto TEXT NOT NULL,
            estado TEXT DEFAULT 'Pendiente'
        )
    ''')
    
    # TABLA 2: Los comentarios de los alumnos (NUEVA)
    # El 'reporte_id' conecta el comentario con su queja correspondiente
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS comentarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reporte_id INTEGER NOT NULL,
            texto_comentario TEXT NOT NULL,
            FOREIGN KEY (reporte_id) REFERENCES reportes (id)
        )
    ''')
    
    conn.commit()
    conn.close()

init_db()

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/', methods=['GET', 'POST'])
def home():
    conn = get_db_connection()
    
    if request.method == 'POST':
        # CASO A: El alumno envía una QUEJA NUEVA
        if 'queja' in request.form:
            categoria_elegida = request.form.get('categoria')
            queja_alumno = request.form.get('queja')
            if queja_alumno:
                conn.execute('INSERT INTO reportes (categoria, texto) VALUES (?, ?)', 
                             (categoria_elegida, queja_alumno))
                conn.commit()
                
        # CASO B: El alumno escribe un COMENTARIO en una queja existente
        elif 'comentario' in request.form:
            reporte_id = request.form.get('reporte_id')
            texto_comentario = request.form.get('comentario')
            if texto_comentario and reporte_id:
                conn.execute('INSERT INTO comentarios (reporte_id, texto_comentario) VALUES (?, ?)', 
                             (reporte_id, texto_comentario))
                conn.commit()
                
        conn.close()
        return redirect(url_for('home'))
        
    # LEER DATOS: Obtenemos todas las quejas
    reportes_bd = conn.execute('SELECT * FROM reportes').fetchall()
    
    # Estructura tipo YouTube: Juntamos cada queja con sus respectivos comentarios
    lista_completa = []
    for reporte in reportes_bd:
        comentarios_de_este_reporte = conn.execute(
            'SELECT texto_comentario FROM comentarios WHERE reporte_id = ?', 
            (reporte['id'],)
        ).fetchall()
        
        lista_completa.append({
            'id': reporte['id'],
            'categoria': reporte['categoria'],
            'texto': reporte['texto'],
            'estado': reporte['estado'],
            'comentarios': comentarios_de_este_reporte  # Lista de comentarios amarrados a esta queja
        })
        
    conn.close()
    return render_template('formulario.html', reportes=lista_completa)

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        usuario = request.form.get('usuario')
        contrasena = request.form.get('contrasena')
        if usuario == 'cbtic8026' and contrasena == '242629':
            session['logueado'] = True
            return redirect(url_for('director'))
        else:
            error = "Usuario o contraseña incorrectos"
    return render_template('login.html', error=error)

@app.route('/director')
def director():
    if not session.get('logueado'):
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    reportes_bd = conn.execute('SELECT * FROM reportes').fetchall()
    
    lista_completa = []
    for reporte in reportes_bd:
        comentarios_de_este_reporte = conn.execute(
            'SELECT texto_comentario FROM comentarios WHERE reporte_id = ?', 
            (reporte['id'],)
        ).fetchall()
        
        lista_completa.append({
            'id': reporte['id'],
            'categoria': reporte['categoria'],
            'texto': reporte['texto'],
            'estado': reporte['estado'],
            'comentarios': comentarios_de_este_reporte
        })
        
    conn.close()
    return render_template('director.html', reportes=lista_completa)

@app.route('/cambiar_estado/<int:id>/<string:nuevo_estado>')
def cambiar_estado(id, nuevo_estado):
    if not session.get('logueado'):
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    conn.execute('UPDATE reportes SET estado = ? WHERE id = ?', (nuevo_estado, id))
    conn.commit()
    conn.close()
    return redirect(url_for('director'))

@app.route('/logout')
def logout():
    session.pop('logueado', None)
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')
