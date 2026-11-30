###from flask import Flask, render_template, request
###from mysql.connector import Error
###from conexão import consultar
###### ANTIGAS IMPORTAÇÕES ######

from decimal import Decimal

from flask import Flask, abort, render_template,request
from mysql.connector import Error

from conexao import consultar, consultar_um


app = Flask(__name__)


@app.route("/")
def inicio():
    return render_template("index.html")


@app.route("/sobre")
def sobre():
    return render_template("sobre.html")


@app.route("/produtos")
def produtos():
    busca = request.args.get("busca", "").strip()
    sql = """
        SELECT p.ID_Produto AS ID, p.Nome_Produto AS Produto,
            c.Categoria, p.Preco_unit AS Preco
            FROM produtos AS p
            INNER JOIN categorias AS c ON c.ID_Categoria = p.ID_Categoria
            WHERE p.Nome_Produto LIKE %s
            ORDER BY p. Nome_Produto
    """
    dados = consultar(sql, (f"%{busca}%",))
    return render_template("tabela.html", titulo="Produtos", dados=dados, busca=busca)


@app.errorhandler(Error)
def erro_banco(erro):
    """Qualquer  erro de banco fora de um fomulário cai aqui."""
    app.logger.error("Falha MySQL %s", erro.errno)
    mensagem = "Falha ao acessar o banco. Confira o .env e se o MySQL está ligado."
    return render_template("erro.html", mensagem=mensagem), 503


@app.route("/categorias")
def categorias():
    sql = "SELECT ID_Ctegoria AS ID, Categoria FROM categorias ORDER BY Categoria"
    return render_template("tabela.html", titulo="categorias", dados=consultar(sql))


@app.route("/locais")
def locais():
    sql = """
        SELECT ID_Local AS ID, Cidade, Estado, Regiao
        FROM locais
        ORDER BY Estado, Cidade
        """
    return render_template("tabela.html", titulo="locais", dados=consultar(sql))


@app.route("/clientes")
def clientes():
    busca = request.args.get("busca", "").strip()
    sql = """
        SELECT ID_Clientes AS ID, Nome, Sobrenome, Email
        FROM cientes
        WHERE COCAT(Nome, Sobrenome) LIKE %s
        ORDER BY Nome, Sobrenome
        """
    dados = consultar(sql, (f"%{busca}%",))
    return render_template(
        "tabela.html",
        titulo="Clientes",
        dados=dados,
        busca=busca,
        vazio="Nenhum cliente com esse nome.",
    )


@app.route("/lojas")
def lojas():
    sql = """
    SELECT l.ID_Loja AS ID, l.Loja, loc.Cidade, loc.Estado
    FROM lojas AS l
    INNER JOIN locais AS loc ON loc.ID_Local = l.ID_Local
    ORDER BY l.Loja
    """
    return render_template("tabela.html", titulo="Lojas", dados=consultar(sql)
                           vazio="Nenhum Vendedor Cadastrado.")

@app.route("/pedidos")
def pedidos():
    sql = """
    SELECT p.ID_Pedido AS ID, p.Data_Pedido AS DATA
    CONCAT(c.Nome, ' ', c.Sobrenome) AS Cliente,
    l.Loja, v.Nome AS Vendedor, s.Descricao AS Status,
    p.Valor_Total AS Total, p.Origem_registro AS Origem
    FROM pedidos AS p
    INNER JOION clientes AS c ON c.ID_Cliente = p.ID_Cliente,
    INNER JOIN lojas AS l ON l.ID_Lojas = p.ID_Loja
    INNER JOIN status_pedido AS s ON s.ID_Status = p.ID_Status
    LEFT JOIN vendedores AS v ON v.ID_Vendedor = p.ID_Vendedor
    ORDER BY pID_Pedido DESC
    LIMIT 100
    """
    return render_template("tabela.html", titulo="Pedidos (100 mais recentes)",
                           dados=consultar(sql), detalhe="pedido_detalhe")


@app.route("/pedidos/<int:ident>")
def pedido_detalhe(ident):
    pedido = consultar_um("""
        SELECT p.ID_Pedido, p.DATA_Pedido, p.Valor_Total,p.Origem_Registro,
            CONCAT(c.Nome, ' ',c.Sobrenome) AS Cliente, l.Loja,
            v.Nome AS Vededor, s.Descricao AS Status
        FROM pedidos AS p
        INNER JOIN clientes AS c ON c.ID_Cliente = p.Cliente
        INNER JOIN lojas AS l ON l.ID_Loja = p.ID_Loja
        INNER JOIN status_pedido AS s ON s.ID_Status = p.ID_Status
        LEFT JOIN vendedores AS v ON v.ID_Vendedor = p.ID_Vendedor
        WHERE p.ID_Pedido = %s
    """, (ident,))
    if pedidos is None:
        abort(404)
    itens = consultar("""
        SELECT pr.Nome_Produto AS Prodto, i.Quantidade, i.Preco_unit AS Preco,
        i.DEsconto_valor AS Desconto,
        i.Quantidade * i.Preco_Unit - Desconto_Valor + i.Ajuse_Valor AS Subtotal
        FROM itens_pedido AS i
        INNER JOIN produtos AS pr ON pr.ID_Produto = i.ID_Produto
        WHERE i.ID_Pedido = %s
        ORDER BY i.ID_Item
    """, (ident,))
    pagamentos = consultar("""
    SELECT pg.ID_Pagamento AS ID, f.Descricao AS Forma, s.Descricao AS Status,
           pg,Valor_Pagmento AS Valor, pg.Data_Pagamento AS Data
    FROM pagamentos AS pg 
    INNER JOIN formas_pagamento AS f ON f.ID_Forma = pg.ID_Forma
    INNER JOIN status_pagamento AS s ON s.ID_Status = pg.ID_Status
    WHERE pg.ID_Pedido = %s
    ORDER BY pg.ID_Pagamento
    """, (ident,))
    soma_itens = sum((i["subtotal"] for i in itens), Decimal("0.00"))
    return render_template("pedido.html", pedido=pedido, itens=itens,
                           pagamentos=pagamentos, soma_itens=soma_itens)    