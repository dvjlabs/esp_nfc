import csv

def crea_nuovo_dict():
    # la lista su cui caricheremo i dati
    dati = []

    file = open("utenti_dominio.csv", "r")
    lettore = csv.DictReader(file, delimiter=",")

    for riga in lettore:
        #formato di partenza
        #{UID:'894673', 'user':'s14567', 'cognome':'topolino', 'nome':'pippo', 'gruppo':'classe1A', 'aula':'laboratorio di informatica'}
        dati.append(riga)
        #print(riga)
    file.close()
    
    
    #UID come chiave
    #gli altri quattro sono i valori, cognome, nome, gruppo e luogo        
    #es: {UID: ('SANTORI', 'NOEMI', 'Classe1AS', 'INFO 1')}
#     dati_nuovi = []
#     for persona in dati:
#         if 'aula' in persona.keys():
#             nuovo_dict = {persona['UID']: (persona['cognome'], persona['nome'], persona['gruppo'], persona['aula'])}
#         else:
#             nuovo_dict = {persona['UID']: (persona['cognome'], persona['nome'], persona['gruppo'])}
#         dati_nuovi.append(nuovo_dict)
        
    return dati#dati_nuovi
        


def get_dati(uid):
    #user è l'UID
    dati = crea_nuovo_dict()
    for utente in dati:
        if uid in utente.keys():
            return utente[uid]

def get_cognome(uid):
    dati = get_dati(uid)
    return dati[0]
    
    
def get_nome(uid):
    dati = get_dati(uid)
    return dati[1]

def get_gruppo(uid):
    """
    Per gli studenti il gruppo è la classe frequentata, per i docenti il gruppo è DOCENTI, per la preside il gruppo è DIRIGENTE
    """
    dati = get_dati(uid)
    return dati[2]

def get_aula(uid):
    dati = get_dati(uid)
    return dati[3]

#-------------------------------------------------------------------------------------------------------


def controlla_luogo(luogo, uid):
    pippo = ''
    dati = crea_nuovo_dict()
    #print(dati)
    for utente in dati:
        if utente['UID'] == uid:
            if utente['aula'] == '':
                pippo = 'ENTRA'
                utente['aula'] = luogo
            else:
                pippo = 'ESCE'
                utente['aula'] = ''
                
    campi = ["UID", "cognome", "nome", "gruppo", "aula"]

    # il parametro newline così impostato assicura che il codice funzioni uguale su Win,Mac,Linux
    file = open("utenti_dominio.csv", "w", newline="") 
    scrittore = csv.DictWriter(file, campi)

    # inserisce l’intestazione nel file
    scrittore.writeheader()

    for riga in dati:
        scrittore.writerow(riga)
    file.close()
    
    return pippo

# --------------------------------------------

if __name__ == "__main__":
    controlla_luogo("INFO1","40:EC:DB:36")