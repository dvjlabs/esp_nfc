from flask import Flask, render_template, request, redirect
import esecuzione_csv_utenti

app = Flask(__name__)


@app.route('/accesso/<uid>/<room>')
def accesso(uid, room):
    
    ret = esecuzione_csv_utenti.controlla_luogo(room,uid)
    # TODO: reload page
    return "ok"

@app.route('/')
def home():

    studentos = esecuzione_csv_utenti.crea_nuovo_dict()
    
    studenti1 = []
    studenti2 = []
    studenti3 = []
    for s in studentos:
        if s.get("aula","") == "INFO1":
            studenti1.append(s)
        elif s.get("aula","") == "A18":
            studenti2.append(s)
        elif s.get("aula","") == "A19":
            studenti3.append(s)

    return render_template('HOME.html',studenti1=studenti1, studentiA18=studenti2, studentiA19=studenti3)

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False)