import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, flash
import os

app = Flask(__name__)
app.secret_key = 'ifsp_campos_do_jordao_limpeza_2024'
DB_PATH = 'database.db'
SENHA_LIMPEZA = "limpeza123" 

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    if not os.path.exists(DB_PATH):
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''CREATE TABLE usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            cj TEXT UNIQUE NOT NULL, 
            email TEXT UNIQUE NOT NULL, 
            senha TEXT NOT NULL,
            tipo TEXT NOT NULL)''')

        cursor.execute('''CREATE TABLE chamados (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            local TEXT NOT NULL, 
            descricao TEXT NOT NULL, 
            solicitante TEXT NOT NULL, 
            cj TEXT NOT NULL,
            status TEXT DEFAULT 'Pendente', 
            data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
            
        cursor.execute('''CREATE TABLE avisos (
            id INTEGER PRIMARY KEY AUTOINCREMENT, texto TEXT NOT NULL, autor TEXT NOT NULL, 
            data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
            
        cursor.execute('''CREATE TABLE estoque (
            id INTEGER PRIMARY KEY AUTOINCREMENT, produto TEXT NOT NULL, quantidade INTEGER NOT NULL, minimo INTEGER NOT NULL)''')
            
        cursor.execute('''CREATE TABLE agendamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT, local TEXT NOT NULL, data_hora TEXT NOT NULL, 
            descricao TEXT NOT NULL, solicitante TEXT NOT NULL, status TEXT DEFAULT 'Pendente',
            lida INTEGER DEFAULT 0, data_conclusao TEXT, data_recusa TEXT)''')
            
        cursor.execute('''CREATE TABLE perdidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            item TEXT NOT NULL, 
            local_encontrado TEXT NOT NULL, 
            quem_entregou TEXT NOT NULL,
            data_entrega_cae TEXT NOT NULL,
            data_encontro TIMESTAMP DEFAULT CURRENT_TIMESTAMP, 
            status TEXT DEFAULT 'Na CAE')''')
            
        cursor.execute("INSERT INTO estoque (produto, quantidade, minimo) VALUES ('Água Sanitária', 2, 5)")
        cursor.execute("INSERT INTO estoque (produto, quantidade, minimo) VALUES ('Papel Higiênico', 20, 10)")
        
        conn.commit()
        conn.close()

init_db()

@app.route('/')
def index():
    if 'user_type' in session: return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login_type = request.form.get('login_type')
        
        if login_type == 'limpeza':
            if request.form.get('senha_limpeza') == SENHA_LIMPEZA:
                session.update({'user_type': 'limpeza', 'role': 'admin', 'nome': 'Equipe de Limpeza', 'email': 'limpeza@ifsp.edu.br', 'cj': 'ADMIN'})
                return redirect(url_for('dashboard'))
            else: 
                flash('Senha da equipe de limpeza incorreta.', 'danger')
                
        elif login_type == 'suap':
            cj = request.form.get('cj').strip().upper()
            senha = request.form.get('senha_suap')
            
            conn = get_db_connection()
            user = conn.execute('SELECT * FROM usuarios WHERE cj = ? AND senha = ?', (cj, senha)).fetchone()
            conn.close()
            
            if user:
                session.update({
                    'user_type': 'suap', 
                    'role': 'aluno', 
                    'user_id': user['id'],
                    'nome': f"Usuário {user['cj']}", 
                    'email': user['email'],
                    'cj': user['cj']
                })
                return redirect(url_for('dashboard'))
            else:
                flash('CJ ou senha incorretos. Se for seu primeiro acesso, cadastre-se.', 'danger')
                
    return render_template('login.html')

@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if request.method == 'POST':
        cj = request.form.get('cj').strip().upper()
        email = request.form.get('email').strip().lower()
        senha = request.form.get('senha')
        tipo = request.form.get('tipo')
        
        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO usuarios (cj, email, senha, tipo) VALUES (?, ?, ?, ?)', (cj, email, senha, tipo))
            conn.commit()
            flash('Cadastro realizado com sucesso! Faça login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Este CJ ou E-mail já está cadastrado.', 'danger')
        finally:
            conn.close()
            
    return render_template('cadastro.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'user_type' not in session: return redirect(url_for('login'))
    conn = get_db_connection()
    chamados = conn.execute('SELECT * FROM chamados ORDER BY data_criacao DESC').fetchall()
    avisos = conn.execute('SELECT * FROM avisos ORDER BY data_criacao DESC').fetchall()
    conn.close()
    return render_template('dashboard.html', chamados=chamados, avisos=avisos, role=session.get('role'))

@app.route('/adicionar_aviso', methods=['POST'])
def adicionar_aviso():
    if session.get('role') != 'admin': return "Acesso Negado", 403
    conn = get_db_connection()
    conn.execute('INSERT INTO avisos (texto, autor) VALUES (?, ?)', (request.form['texto'], session['nome']))
    conn.commit(); conn.close()
    return redirect(url_for('dashboard'))

@app.route('/editar_aviso/<int:id>', methods=['POST'])
def editar_aviso(id):
    if session.get('role') != 'admin': return "Acesso Negado", 403
    conn = get_db_connection()
    conn.execute('UPDATE avisos SET texto = ? WHERE id = ?', (request.form['texto'], id))
    conn.commit(); conn.close()
    return redirect(url_for('dashboard'))

@app.route('/excluir_aviso/<int:id>', methods=['POST'])
def excluir_aviso(id):
    if session.get('role') != 'admin': return "Acesso Negado", 403
    conn = get_db_connection()
    conn.execute('DELETE FROM avisos WHERE id = ?', (id,))
    conn.commit(); conn.close()
    return redirect(url_for('dashboard'))

@app.route('/reportar', methods=['GET', 'POST'])
def reportar():
    if 'user_type' not in session: return redirect(url_for('login'))
    if request.method == 'POST':
        conn = get_db_connection()
        conn.execute('INSERT INTO chamados (local, descricao, solicitante, cj) VALUES (?, ?, ?, ?)', 
                     (request.form['local'], request.form['descricao'], session['nome'], session.get('cj', 'N/A')))
        conn.commit(); conn.close()
        flash('Solicitação de limpeza enviada com sucesso!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('reportar.html')

@app.route('/atualizar_status/<int:id>', methods=['POST'])
def atualizar_status(id):
    if session.get('role') != 'admin': return "Acesso Negado", 403
    conn = get_db_connection()
    conn.execute('UPDATE chamados SET status = ? WHERE id = ?', (request.form['status'], id))
    conn.commit(); conn.close()
    return redirect(url_for('dashboard'))

@app.route('/editar_chamado/<int:id>', methods=['POST'])
def editar_chamado(id):
    if 'user_type' not in session: return redirect(url_for('login'))
    conn = get_db_connection()
    chamado = conn.execute('SELECT * FROM chamados WHERE id = ?', (id,)).fetchone()
    if session.get('role') == 'aluno' and chamado['cj'] != session.get('cj'):
        flash('Acesso negado.', 'danger'); return redirect(url_for('dashboard'))
    conn.execute('UPDATE chamados SET local = ?, descricao = ? WHERE id = ?', (request.form['local'], request.form['descricao'], id))
    conn.commit(); conn.close()
    flash('Chamado atualizado com sucesso!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/excluir_chamado/<int:id>', methods=['POST'])
def excluir_chamado(id):
    if 'user_type' not in session: return redirect(url_for('login'))
    conn = get_db_connection()
    chamado = conn.execute('SELECT * FROM chamados WHERE id = ?', (id,)).fetchone()
    if session.get('role') == 'aluno' and chamado['cj'] != session.get('cj'):
        flash('Acesso negado.', 'danger'); return redirect(url_for('dashboard'))
    conn.execute('DELETE FROM chamados WHERE id = ?', (id,))
    conn.commit(); conn.close()
    flash('Chamado excluído com sucesso!', 'danger')
    return redirect(url_for('dashboard'))

@app.route('/estoque', methods=['GET', 'POST'])
def estoque():
    if 'user_type' not in session or session.get('role') != 'admin': return redirect(url_for('dashboard'))
    conn = get_db_connection()
    if request.method == 'POST':
        try:
            conn.execute('INSERT INTO estoque (produto, quantidade, minimo) VALUES (?, ?, ?)', 
                         (request.form['produto'], int(request.form['quantidade']), int(request.form['minimo'])))
            conn.commit()
            flash('Produto adicionado!', 'success')
        except ValueError: 
            flash('Erro: Digite apenas números.', 'danger')
    itens = conn.execute('SELECT * FROM estoque ORDER BY produto ASC').fetchall()
    conn.close()
    return render_template('estoque.html', itens=itens, role=session.get('role'))

@app.route('/atualizar_estoque/<int:id>/<acao>')
def atualizar_estoque(id, acao):
    if session.get('role') != 'admin': return "Acesso Negado", 403
    conn = get_db_connection()
    if acao == 'add': conn.execute('UPDATE estoque SET quantidade = quantidade + 1 WHERE id = ?', (id,))
    elif acao == 'sub': conn.execute('UPDATE estoque SET quantidade = quantidade - 1 WHERE id = ? AND quantidade > 0', (id,))
    elif acao == 'del': conn.execute('DELETE FROM estoque WHERE id = ?', (id,))
    conn.commit(); conn.close()
    return redirect(url_for('estoque'))

@app.route('/agendamentos', methods=['GET', 'POST'])
def agendamentos():
    if 'user_type' not in session: return redirect(url_for('login'))
    conn = get_db_connection()
    if request.method == 'POST' and session.get('role') != 'admin':
        conn.execute('INSERT INTO agendamentos (local, data_hora, descricao, solicitante) VALUES (?, ?, ?, ?)', 
                     (request.form['local'], request.form['data_hora'], request.form['descricao'], session['nome']))
        conn.commit()
        flash('Solicitação de agendamento enviada!', 'success')
    agendamentos = conn.execute('SELECT * FROM agendamentos ORDER BY data_hora DESC').fetchall()
    conn.close()
    return render_template('agendamentos.html', agendamentos=agendamentos, role=session.get('role'))

@app.route('/atualizar_agendamento/<int:id>', methods=['POST'])
def atualizar_agendamento(id):
    if session.get('role') != 'admin': return "Acesso Negado", 403
    novo_status = request.form['status']
    data_conclusao = request.form.get('data_conclusao', '')
    data_recusa = request.form.get('data_recusa', '')
    conn = get_db_connection()
    conn.execute('UPDATE agendamentos SET status = ?, lida = 1, data_conclusao = ?, data_recusa = ? WHERE id = ?', 
                 (novo_status, data_conclusao, data_recusa, id))
    conn.commit(); conn.close()
    flash('Agendamento atualizado com sucesso!', 'success')
    return redirect(url_for('agendamentos'))

# --- NOVAS ROTAS: ALUNO EDITA/EXCLUI AGENDAMENTO ---
@app.route('/editar_agendamento/<int:id>', methods=['POST'])
def editar_agendamento(id):
    if 'user_type' not in session: return redirect(url_for('login'))
    
    conn = get_db_connection()
    agendamento = conn.execute('SELECT * FROM agendamentos WHERE id = ?', (id,)).fetchone()
    
    # Segurança: O aluno só pode editar o que é dele
    if session.get('role') == 'aluno' and agendamento['solicitante'] != session['nome']:
        flash('Você não tem permissão para editar este agendamento.', 'danger')
        return redirect(url_for('agendamentos'))
        
    local = request.form['local']
    data_hora = request.form['data_hora']
    descricao = request.form['descricao']
    
    conn.execute('UPDATE agendamentos SET local = ?, data_hora = ?, descricao = ? WHERE id = ?', (local, data_hora, descricao, id))
    conn.commit(); conn.close()
    
    flash('Agendamento atualizado com sucesso!', 'success')
    return redirect(url_for('agendamentos'))

@app.route('/excluir_agendamento/<int:id>', methods=['POST'])
def excluir_agendamento(id):
    if 'user_type' not in session: return redirect(url_for('login'))
    
    conn = get_db_connection()
    agendamento = conn.execute('SELECT * FROM agendamentos WHERE id = ?', (id,)).fetchone()
    
    # Segurança: O aluno só pode excluir o que é dele
    if session.get('role') == 'aluno' and agendamento['solicitante'] != session['nome']:
        flash('Você não tem permissão para excluir este agendamento.', 'danger')
        return redirect(url_for('agendamentos'))
        
    conn.execute('DELETE FROM agendamentos WHERE id = ?', (id,))
    conn.commit(); conn.close()
    
    flash('Agendamento excluído com sucesso!', 'danger')
    return redirect(url_for('agendamentos'))
# ---------------------------------------------------

@app.route('/perdidos', methods=['GET', 'POST'])
def perdidos():
    if 'user_type' not in session: return redirect(url_for('login'))
    conn = get_db_connection()
    if request.method == 'POST':
        if session.get('role') != 'admin': return "Acesso Negado", 403
        conn.execute('INSERT INTO perdidos (item, local_encontrado, quem_entregou, data_entrega_cae) VALUES (?, ?, ?, ?)', 
                     (request.form['item'], request.form['local_encontrado'], request.form['quem_entregou'], request.form['data_entrega_cae']))
        conn.commit()
        flash('Item registrado com sucesso!', 'success')
        return redirect(url_for('perdidos'))
    itens = conn.execute('SELECT * FROM perdidos ORDER BY data_encontro DESC').fetchall()
    conn.close()
    return render_template('perdidos.html', itens=itens, role=session.get('role'))

@app.route('/editar_perdido/<int:id>', methods=['POST'])
def editar_perdido(id):
    if session.get('role') != 'admin': return "Acesso Negado", 403
    conn = get_db_connection()
    conn.execute('UPDATE perdidos SET item = ?, local_encontrado = ?, quem_entregou = ?, data_entrega_cae = ? WHERE id = ?', 
                 (request.form['item'], request.form['local_encontrado'], request.form['quem_entregou'], request.form['data_entrega_cae'], id))
    conn.commit(); conn.close()
    flash('Item atualizado!', 'success')
    return redirect(url_for('perdidos'))

@app.route('/excluir_perdido/<int:id>', methods=['POST'])
def excluir_perdido(id):
    if session.get('role') != 'admin': return "Acesso Negado", 403
    conn = get_db_connection()
    conn.execute('DELETE FROM perdidos WHERE id = ?', (id,))
    conn.commit(); conn.close()
    flash('Item excluído!', 'danger')
    return redirect(url_for('perdidos'))

@app.route('/relatorios')
def relatorios():
    if session.get('role') != 'admin': return "Acesso Negado", 403
    conn = get_db_connection()
    total = conn.execute('SELECT COUNT(*) FROM chamados').fetchone()[0]
    pendentes = conn.execute('SELECT COUNT(*) FROM chamados WHERE status = "Pendente"').fetchone()[0]
    concluidos = conn.execute('SELECT COUNT(*) FROM chamados WHERE status = "Concluído"').fetchone()[0]
    locais = conn.execute('SELECT local, COUNT(*) as qtd FROM chamados GROUP BY local ORDER BY qtd DESC').fetchall()
    recusados = conn.execute('SELECT local, data_recusa FROM agendamentos WHERE status = "Recusado" ORDER BY data_recusa DESC').fetchall()
    conn.close()
    return render_template('relatorios.html', total=total, pendentes=pendentes, concluidos=concluidos, locais=locais, recusados=recusados)

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)