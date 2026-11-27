
import email, imaplib, mimetypes, re, smtplib
from datetime import datetime
from email.header import decode_header, make_header
from email.message import EmailMessage
from email.utils import parsedate_to_datetime

import streamlit as st

st.set_page_config(page_title="Courrier", page_icon="✉️", layout="wide")
S = st.session_state
S.setdefault("cfg", {"user": "", "pwd": "", "smtp": "smtp.gmail.com", "imap": "imap.gmail.com"})
S.setdefault("stats", {"sent": 0, "archived": 0, "alerts": 0})
S.setdefault("alerted", set())
cfg = S.cfg


class MailError(Exception):
    pass


# ---------- Fonctions e-mail ----------
def dh(v):
    try:
        return str(make_header(decode_header(v or "")))
    except Exception:
        return v or ""


def need_login():
    if not (cfg["user"] and cfg["pwd"]):
        raise MailError("Renseignez d'abord vos identifiants dans le menu de gauche.")


def connect():
    need_login()
    try:
        M = imaplib.IMAP4_SSL(cfg["imap"], timeout=20)
        M.login(cfg["user"], cfg["pwd"])
    except imaplib.IMAP4.error:
        raise MailError("Connexion refusée : vérifiez l'adresse et le mot de passe d'application.")
    except OSError:
        raise MailError(f"Serveur IMAP injoignable ({cfg['imap']}).")
    M.select("INBOX")
    return M


def smtp_send(msg):
    need_login()
    try:
        with smtplib.SMTP_SSL(cfg["smtp"], 465, timeout=20) as s:
            s.login(cfg["user"], cfg["pwd"])
            s.send_message(msg)
    except smtplib.SMTPAuthenticationError:
        raise MailError("Connexion refusée : vérifiez l'adresse et le mot de passe d'application.")
    except OSError:
        raise MailError(f"Serveur SMTP injoignable ({cfg['smtp']}).")


def body(msg):
    out = []
    for p in (msg.walk() if msg.is_multipart() else [msg]):
        if p.get_content_type() == "text/plain" and not p.get_filename():
            out.append((p.get_payload(decode=True) or b"").decode(p.get_content_charset() or "utf-8", "replace"))
    return "\n".join(out)


def fetch(M, uids, with_body=False):
    res = []
    for u in uids:
        _, d = M.uid("fetch", u, "(BODY.PEEK[])")  # PEEK : ne marque pas comme lu
        m = email.message_from_bytes(d[0][1])
        try:
            date = parsedate_to_datetime(m["Date"]).strftime("%d/%m %H:%M")
        except Exception:
            date = m["Date"] or ""
        item = {"uid": u.decode(), "from": dh(m["From"]), "subject": dh(m["Subject"]), "date": date}
        if with_body:
            item["body"] = body(m)
        res.append(item)
    return res


def search(M, *crit):
    return M.uid("search", None, *(crit or ("ALL",)))[1][0].split()


def q(s):
    return '"' + s.replace('"', "") + '"'


def show(items, tags=None):
    if not items:
        st.info("Aucun message.")
    for m in items:
        with st.container(border=True):
            extra = "  " + " ".join(f":orange-badge[{t}]" for t in tags(m)) if tags else ""
            st.markdown(f"**{m['subject'] or '(sans objet)'}**{extra}")
            st.caption(f"{m['from']} — {m['date']}")


def safe(fn, *a):
    """Exécute fn et affiche l'erreur en français au lieu de planter."""
    try:
        return fn(*a)
    except MailError as e:
        st.error(str(e))
    except re.error as e:
        st.error(f"Expression régulière invalide : {e}")
    except Exception as e:
        st.error(f"Erreur inattendue : {e}")


# ---------- Actions ----------
def do_overview():
    M = connect()
    ids = search(M, "UNSEEN")
    return len(ids), fetch(M, ids[-5:][::-1])


def do_send(to, subject, prenom, nom, message, up):
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", to):
        raise MailError("Adresse du destinataire invalide.")
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = cfg["user"], to, subject or "Message"
    msg.set_content(f"Bonjour {prenom} {nom},\n\n{message}".replace("  ", " "))
    if up:
        mt = (mimetypes.guess_type(up.name)[0] or "application/octet-stream").split("/")
        msg.add_attachment(up.getvalue(), maintype=mt[0], subtype=mt[1], filename=up.name)
    smtp_send(msg)
    S.stats["sent"] += 1


def do_filter(sender, subject, since, regex):
    rx = re.compile(regex, re.I | re.M) if regex else None
    crit = []
    if sender: crit += ["FROM", q(sender)]
    if subject: crit += ["SUBJECT", q(subject)]
    if since: crit += ["SINCE", since.strftime("%d-%b-%Y")]
    M = connect()
    items = fetch(M, search(M, *crit)[-40:][::-1], with_body=True)
    return [m for m in items if not rx or rx.search(m["body"])]


def do_archive(rules, move):
    M, done = connect(), {c: 0 for c in rules}
    for m in fetch(M, search(M)[-50:], with_body=True):
        text = f"{m['from']} {m['subject']} {m['body']}".lower()
        for cat, kws in rules.items():
            if any(k.lower() in text for k in kws):
                M.create(f"Archive/{cat}")
                M.uid("copy", m["uid"], f"Archive/{cat}")
                if move:
                    M.uid("store", m["uid"], "+FLAGS", "\\Deleted")
                done[cat] += 1
                break
    if move:
        M.expunge()
    S.stats["archived"] += sum(done.values())
    return done


def do_alert(kws, notify):
    M, hits = connect(), []
    for m in fetch(M, search(M, "UNSEEN")[-30:], with_body=True):
        found = [k for k in kws if k in f"{m['subject']} {m['body']}".lower()]
        if not found or m["subject"].startswith("[ALERTE]"):
            continue  # ignore nos propres alertes (sinon boucle infinie)
        new = m["uid"] not in S.alerted
        hits.append({**{k: m[k] for k in ("subject", "from", "date")}, "found": found, "new": new})
        if new:
            S.alerted.add(m["uid"])
            S.stats["alerts"] += 1
            if notify:
                a = EmailMessage()
                a["From"], a["To"], a["Subject"] = cfg["user"], cfg["user"], f"[ALERTE] {', '.join(found)}"
                a.set_content(f"Mot-clé trouvé dans : {m['subject']}\nDe : {m['from']}\nDate : {m['date']}")
                smtp_send(a)
    return hits


# ---------- Barre latérale : connexion ----------
with st.sidebar:
    st.title(" Courrier")
    st.subheader("Connexion")
    u = st.text_input("Adresse e-mail", value=cfg["user"], placeholder="vous@exemple.com")
    p = st.text_input("Mot de passe d'application", type="password", value=cfg["pwd"])
    with st.expander("Serveurs"):
        sm = st.text_input("SMTP", value=cfg["smtp"])
        im = st.text_input("IMAP", value=cfg["imap"])
    if st.button("Tester et enregistrer", type="primary", use_container_width=True):
        cfg.update(user=u.strip(), pwd=p.strip(), smtp=sm.strip(), imap=im.strip())
        if safe(lambda: connect().logout() or True):
            st.success("Connexion réussie.")
    st.caption(f"Connecté : {cfg['user']}" if cfg["user"] and cfg["pwd"] else "Non connecté")

tab_home, tab_send, tab_filter, tab_arch, tab_alert = st.tabs(
    ["Accueil", "Envoyer", "Filtrer", "Archiver", "Alertes"])

# ---------- Accueil ----------
with tab_home:
    st.header("Boîte de réception")
    c1, c2, c3, c4 = st.columns(4)
    st.button("Actualiser")
    res = safe(do_overview) if cfg["user"] and cfg["pwd"] else None
    c1.metric("Non lus", res[0] if res else "–")
    c2.metric("Envoyés", S.stats["sent"])
    c3.metric("Archivés", S.stats["archived"])
    c4.metric("Alertes", S.stats["alerts"])
    if res:
        st.subheader("5 derniers non lus")
        show(res[1])
    elif not cfg["user"]:
        st.info("Connectez-vous dans le menu de gauche pour afficher vos messages.")

# ---------- Envoyer ----------
with tab_send:
    st.header("Envoyer un message")
    with st.form("send"):
        a, b = st.columns(2)
        to = a.text_input("Destinataire")
        subject = b.text_input("Objet")
        prenom = a.text_input("Prénom")
        nom = b.text_input("Nom")
        message = st.text_area("Message", height=140)
        up = st.file_uploader("Fichier joint (facultatif)")
        if st.form_submit_button("Envoyer le message", type="primary"):
            if safe(lambda: do_send(to, subject, prenom, nom, message, up) or True):
                st.success(f"Message envoyé à {to}" + (" avec pièce jointe." if up else "."))

# ---------- Filtrer ----------
with tab_filter:
    st.header("Filtrer les messages")
    with st.form("filter"):
        a, b = st.columns(2)
        f_from = a.text_input("Expéditeur contient")
        f_sub = b.text_input("Objet contient")
        f_since = a.date_input("Reçu depuis le", value=None)
        f_rx = b.text_input("Expression régulière dans le corps", placeholder=r"\b\d{6}\b")
        go = st.form_submit_button("Lancer le filtre", type="primary")
    if go:
        items = safe(do_filter, f_from, f_sub, f_since, f_rx)
        if items is not None:
            st.write(f"{len(items)} résultat(s)")
            show(items)

# ---------- Archiver ----------
with tab_arch:
    st.header("Archiver par catégorie")
    st.caption("Une catégorie par ligne : nom: mot1, mot2. Les 50 derniers messages sont rangés dans Archive/nom.")
    txt = st.text_area("Règles", height=130, value="factures: facture, invoice, paiement\n"
                       "personnel: famille, ami, anniversaire\nprojets: projet, réunion, deadline")
    move = st.checkbox("Déplacer les messages (sinon, simple copie)")
    if st.button("Archiver", type="primary"):
        rules = {}
        for line in txt.splitlines():
            if ":" in line:
                n, k = line.split(":", 1)
                rules[n.strip()] = [x.strip() for x in k.split(",") if x.strip()]
        done = safe(do_archive, rules, move)
        if done is not None:
            st.success("Archivage terminé : " + ", ".join(f"{c} : {n}" for c, n in done.items()))

# ---------- Alertes ----------
with tab_alert:
    st.header("Alerte par mot-clé")
    kw = st.text_input("Mots-clés, séparés par des virgules", value="urgent, important, facture")
    notify = st.checkbox("M'envoyer l'alerte par e-mail", value=True)
    auto = st.checkbox("Vérifier automatiquement chaque minute")
    kws = [k.strip().lower() for k in kw.split(",") if k.strip()]

    def alert_panel():
        if auto or st.button("Vérifier maintenant", type="primary"):
            hits = safe(do_alert, kws, notify)
            if hits is not None:
                st.write(f"{len(hits)} message(s) concerné(s) — {datetime.now():%H:%M:%S}")
                show(hits, lambda m: m["found"])

    st.fragment(run_every=60 if auto else None)(alert_panel)()