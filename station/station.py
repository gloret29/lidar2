#!/usr/bin/env python3
"""Station lidar2 : reçoit les scans en UDP, les enregistre et les montre sur une page web."""
import base64, http.client, ipaddress, json, os, re, shutil, signal, socket, struct, subprocess, sys, tempfile, threading, time
import urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

import numpy as np
import open3d as o3d

from lidar_host import FLAG_SCAN_END, FLAG_SCAN_START, FLAG_TEST, FLAG_TEST_POS2
from lidar_host.protocol import parse_packet
from lidar_host.receiver import CloudAccumulator
from lidar_host.reliable import Reassembler
from lidar_host.transform import Calibration, polar_to_cartesian
from lidar_host import calibrate, plan

BASE = Path(os.environ.get("LIDAR_BASE", "/var/lib/lidar2"))
SCANS = Path(os.environ.get("LIDAR_SCANS", "/var/lib/lidar2/scans"))
CALIB = Path(os.environ.get("LIDAR_CALIB", "/var/lib/lidar2/calibration.json"))
WEB = Path(__file__).resolve().parent / "web"
UDP_PORT = int(os.environ.get("LIDAR_UDP", "9000"))
HTTP_PORT = int(os.environ.get("LIDAR_HTTP", "80"))
SCANNER = os.environ.get("LIDAR_SCANNER", "")   # adresse du scanner, tant que la page n'en enregistre pas
SCANNER_PORT = os.environ.get("LIDAR_SCANNER_PORT", "80")
SILENCE_S = 15        # sans paquet : scan considéré comme interrompu
SILENCE_REPRISE_S = 60  # idem si le scanner sait renvoyer : il garde tout pendant une coupure Wi-Fi
MIN_POINTS = 1000
DEPOT = BASE / "depot"                 # copie du dépôt GitHub
FIRMWARE = BASE / "firmware"           # dernier firmware compilé
PIO = os.environ.get("LIDAR_PIO", "/opt/lidar2/pio/bin/pio")
NOM = re.compile(r"^[\w-][\w.-]*\.(pcd|ply)$")
CAT = re.compile(r"^[\w-][\w '-]{0,49}$")   # une catégorie = un sous-dossier ; "" = sans catégorie
CORBEILLE = SCANS / ".corbeille"
GARDE_J = 30                              # durée de conservation dans la corbeille
RECEPTION = BASE / "reception.json"       # catégorie des prochains scans
RELEVE = BASE / "releve.json"             # relevé guidé en cours
PROPOSITION = BASE / "calibration_proposee.json"
PRECEDENTE = BASE / "calibration_precedente.json"
disque = threading.RLock()                # un seul rangement ou enregistrement à la fois
BIN = Path(sys.executable).parent


class Recepteur:
    def __init__(self):
        self.acc = CloudAccumulator(Calibration.load(CALIB))
        self.dernier = 0.0
        self.source = None
        self.flux = Reassembler()
        self.scan_id = 0
        self.adresse = None
        self.message = ""
        self.recus = 0           # points bruts du scan en cours
        self.essai = 0           # test d'envoi, mesures fictives : position 1 ou 2
        # Vue en direct : (numéro du scan, points float32, nombre). Le triplet est
        # remplacé d'un bloc, les lecteurs n'ont donc pas besoin de verrou.
        self.direct = (int(time.time()) & 0x7FFFFFFF, np.empty((0, 3), np.float32), 0)
        self.bilans = []         # réponses au scanner, répétées car l'UDP peut en perdre

    def montrer(self, pts, debut):
        serie, buf, n = self.direct
        if debut:
            serie, buf, n = serie + 1, np.empty((1 << 17, 3), np.float32), 0
        fin = n + len(pts)
        if fin > len(buf):
            buf = np.concatenate([buf[:n], np.empty((max(len(buf), len(pts)), 3), np.float32)])
        buf[n:fin] = pts
        self.direct = (serie, buf, fin)

    def suite(self, serie, n):
        """Points du scan en cours à partir du n-ième ; tout si le scan a changé."""
        s, buf, total = self.direct
        n = min(max(n, 0), total) if serie == s else 0
        fin = min(total, n + 200_000)
        return struct.pack("<III", s, n, total) + buf[n:fin].tobytes()

    def nouveau(self):
        self.acc = CloudAccumulator(Calibration.load(CALIB))

    def clore(self, complet):
        acc, self.acc = self.acc, CloudAccumulator(Calibration.load(CALIB))
        acc.essai = self.essai
        if len(acc) >= MIN_POINTS:
            threading.Thread(target=self.enregistrer, args=(acc, complet)).start()

    def enregistrer(self, acc, complet):
        with disque:
            guide = releve()
            dossier = SCANS / guide["cat"] if guide else SCANS if acc.essai else SCANS / reception()
            dossier.mkdir(exist_ok=True)
            nom = libre(dossier, time.strftime((f"essai_envoi_position{acc.essai}" if acc.essai else "scan") + "_%Y-%m-%d_%Hh%M%S") + ("" if complet else "_incomplet"))
            pts = acc.snapshot()
            c = o3d.geometry.PointCloud()
            c.points = o3d.utility.Vector3dVector(pts)
            tmp = SCANS / f".{nom}.pcd"
            if not o3d.io.write_point_cloud(str(tmp), c):
                self.message = "Échec d'enregistrement du scan"
                print(self.message, flush=True)
                return
            brut = acc.raw()
            if len(brut["rho_mm"]) == len(pts):
                np.savez_compressed(dossier / f"{nom}.npz", **brut)
            tmp.rename(dossier / f"{nom}.pcd")
            notes = [f"pièce fictive, position {acc.essai}"] if acc.essai else []
            if not complet: notes.append("transmission interrompue")
            if acc.shock: notes.append("choc détecté, scan suspect")
            if acc.calib.g_scan is None and not acc.essai: notes.append("inclinaison non mesurée")
            if acc.dropped: notes.append(f"{acc.dropped} paquets perdus")
            if acc.points_lost: notes.append(f"{acc.points_lost} points perdus dans le scanner")
            (dossier / f"{nom}.json").write_text(json.dumps({"points": len(pts), "notes": notes, **({"essai": True} if acc.essai else {})}))
            self.message = f"{nom} enregistré{f' dans {dossier.name}' if dossier != SCANS else ''} : {len(pts)} points"
            print(self.message, notes, flush=True)
            if guide:
                guide["positions"].append({"nom": f"{nom}.pcd", "avis": "calcul"})
                RELEVE.write_text(json.dumps(guide))
        if guide:
            en_tache("Contrôle du recouvrement", controler, guide["cat"], f"{nom}.pcd", attendre=1800)

    def ecouter(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 22)
        s.bind(("", UDP_PORT))
        s.settimeout(0.1)
        while True:
            a = None
            try:
                d, a = s.recvfrom(65535)
            except socket.timeout:
                d = b""
            t = time.monotonic()
            try:
                if d and parse_packet(d) is not None:
                    self.dernier, self.source, self.adresse = time.time(), a[0], a
                prets = self.flux.feed(d, t) if d else []
                tardifs, demande = self.flux.tick(t)
                for p in prets + tardifs:
                    self.traiter(p)
                if demande and self.adresse:
                    s.sendto(demande, self.adresse)
                self.bilans = [(b, n - 1) for b, n in self.bilans if n]
                for b, _ in self.bilans:
                    s.sendto(b, self.adresse)
                patience = SILENCE_REPRISE_S if self.flux.active else SILENCE_S
                if len(self.acc) and time.time() - self.dernier > patience:
                    for p in self.flux.flush():
                        self.traiter(p)
                    if len(self.acc):
                        self.clore(False)
            except OSError:
                pass             # réseau coupé : nouvelle demande au prochain tour
            except Exception as e:
                print("paquet ignoré :", e, flush=True)

    def traiter(self, d):
        p = parse_packet(d)
        if p is None:
            return
        # Un nouveau scan commence alors que le précédent n'a pas été clos.
        nouveau = p.scan_id != self.scan_id or p.gravity is not None or p.flags & FLAG_SCAN_START
        if len(self.acc) and nouveau:
            self.clore(False)
        if p.scan_id != self.scan_id or p.flags & FLAG_SCAN_START:
            self.recus = 0
        self.scan_id = p.scan_id
        self.essai = (2 if p.flags & FLAG_TEST_POS2 else 1) if p.flags & FLAG_TEST else 0
        self.recus += len(p)
        debut = not len(self.acc)
        if self.acc.add_datagram(d):
            self.montrer(self.acc._chunks[-1], debut)
        if p.flags & FLAG_SCAN_END:
            if self.essai:
                self.bilans.append((struct.pack("<IHHII", 0x4252444C, p.scan_id, 0, self.recus,
                                                self.acc.dropped), 5))
            self.clore(True)


rec = Recepteur()
tache = {"nom": "", "etat": ""}
verrou = threading.Lock()


def lancer(nom, args, dossier, sortie):
    """Un seul calcul à la fois ; la sortie n'apparaît qu'une fois complète."""
    if not verrou.acquire(blocking=False):
        return False
    tache.update(nom=nom, etat="en cours")

    def run():
        tmp = SCANS / ("." + sortie)
        try:
            r = subprocess.run([*args, "--output", str(tmp)], capture_output=True, text=True, timeout=1800)
            print(r.stdout[-1500:], r.stderr[-1500:], flush=True)
            if r.returncode or not tmp.exists():
                tache["etat"] = "échec : " + ((r.stderr or r.stdout).strip().splitlines() or ["mémoire insuffisante ?"])[-1][:200]
            else:
                tmp.rename(dossier / sortie)
                bilan = re.search(r"\[clean\] (\d+) (\w+) -> (\d+)", r.stdout)
                avis = f" ({bilan[1]} {bilan[2]} avant, {bilan[3]} après)" if bilan else ""
                # La position la moins bien raccordée limite tout l'assemblage.
                pos = re.findall(r"position (\d+): recouvrement (\d+)%, écart ([\d.]+) cm", r.stdout)
                if pos:
                    n, rc, ec = min(pos, key=lambda p: int(p[1]))
                    avis = f" ({rc} % en commun" + (f" au moins, position {n}" if len(pos) > 1 else "") + f", écart {ec.replace('.', ',')} cm)"
                avis += " Assemblage douteux : pas assez de recouvrement, ou pièce trop symétrique." if "douteux" in r.stdout else ""
                tache["etat"] = f"terminé : {sortie}{avis}"
        except subprocess.TimeoutExpired:
            tache["etat"] = "échec : trop long"
        finally:
            tmp.unlink(missing_ok=True)
            verrou.release()

    threading.Thread(target=run).start()
    return True


def en_tache(nom, fonction, *args, attendre=0):
    """Lance `fonction` seule en arrière-plan ; elle renvoie le message final."""
    if not (verrou.acquire(timeout=attendre) if attendre else verrou.acquire(blocking=False)):
        return False
    tache.update(nom=nom, etat="en cours")

    def run():
        try:
            tache["etat"] = "terminé : " + fonction(*args)
        except subprocess.TimeoutExpired:
            tache["etat"] = "échec : trop long"
        except Exception as e:
            tache["etat"] = f"échec : {e}"
        finally:
            print(nom, tache["etat"], flush=True)
            verrou.release()

    threading.Thread(target=run).start()
    return True


class Console:
    """Sortie en direct de la dernière compilation ou du dernier envoi."""
    MAX = 4000                       # lignes gardées
    ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

    def __init__(self):
        self.verrou, self.passage, self.debut, self.lignes = threading.Lock(), 0, 0, []
        self.titre = ""

    def ouvrir(self, titre):
        with self.verrou:
            self.passage, self.debut, self.lignes, self.titre = time.time_ns() // 10**6, 0, [], titre

    def ecrire(self, ligne):
        with self.verrou:
            self.lignes.append(self.ANSI.sub("", ligne).rstrip()[:500])
            trop = len(self.lignes) - self.MAX
            if trop > 0:
                del self.lignes[:trop]
                self.debut += trop

    def depuis(self, passage, n):
        """Lignes à partir de la n-ième ; tout depuis le début si le passage a changé."""
        with self.verrou:
            if passage != self.passage:
                n = 0
            return {"passage": self.passage, "titre": self.titre, "suivant": self.debut + len(self.lignes),
                    "lignes": self.lignes[max(0, n - self.debut):]}


console = Console()


def commande(args, delai, montrer=True):
    """Lance une commande et renvoie sa sortie, recopiée ligne à ligne dans la console."""
    env = dict(os.environ, HOME=str(BASE), PLATFORMIO_CORE_DIR=str(BASE / "platformio"), PYTHONUNBUFFERED="1",
               PLATFORMIO_SETTING_ENABLE_TELEMETRY="no", GIT_TERMINAL_PROMPT="0")
    if montrer:
        console.ecrire("$ " + " ".join([Path(args[0]).name, *args[1:]]))
    r = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                         text=True, errors="replace", env=env, start_new_session=True)
    expire = threading.Event()

    def couper():
        expire.set()
        try:
            os.killpg(r.pid, signal.SIGKILL)   # avec les compilateurs lancés par la commande
        except ProcessLookupError:
            pass

    garde = threading.Timer(delai, couper)
    garde.start()
    lignes = []
    try:
        for ligne in r.stdout:
            lignes.append(ligne)
            if montrer:
                console.ecrire(ligne)
        r.wait()
    finally:
        garde.cancel()
    if expire.is_set():
        raise subprocess.TimeoutExpired(args, delai)
    txt = "".join(lignes)
    if r.returncode:
        print(txt[-4000:], flush=True)
        err = [l.strip() for l in lignes if re.search(r"error|fatal", l, re.I)]
        raise RuntimeError((err or txt.strip().splitlines() or ["commande en échec"])[0][:250])
    return txt


def avec_console(titre, fonction):
    """Ouvre une console neuve pour `fonction` et y écrit le résultat."""
    def run(*args):
        console.ouvrir(titre)
        t = time.time()
        try:
            bilan = fonction(*args)
        except subprocess.TimeoutExpired:
            console.ecrire("ÉCHEC : trop long, commande arrêtée")
            raise
        except Exception as e:
            console.ecrire(f"ÉCHEC : {e}")
            raise
        console.ecrire(f"TERMINÉ en {time.time() - t:.0f} s : {bilan}")
        return bilan
    return run


def compiler():
    # --ff-only : une modification faite à la main dans le dépôt n'est jamais écrasée.
    commande(["git", "-C", str(DEPOT), "pull", "--ff-only"], 120)
    commande([PIO, "run", "-d", str(DEPOT / "firmware"), "-e", "usb"], 1800)
    version = re.search(r'FIRMWARE_VERSION "([^"]+)"', (DEPOT / "firmware/include/config.h").read_text())[1]
    commit = commande(["git", "-C", str(DEPOT), "log", "-1", "--format=%h"], 20, False).strip()
    tmp = FIRMWARE / ".firmware.bin"
    shutil.copyfile(DEPOT / "firmware/.pio/build/usb/firmware.bin", tmp)
    tmp.rename(FIRMWARE / "firmware.bin")
    (FIRMWARE / "firmware.json").write_text(json.dumps({"version": version, "commit": commit, "date": time.time()}))
    return f"firmware {version} ({commit}) prêt à envoyer"


def firmware():
    j = FIRMWARE / "firmware.json"
    return json.loads(j.read_text()) if j.exists() and (FIRMWARE / "firmware.bin").exists() else None


class Protege(RuntimeError):
    """Firmware antérieur à 0.8.0 : sa page demande un mot de passe."""


def demander(ip, chemin, mdp="", corps=None, typ=None, delai=10):
    q = urllib.request.Request(f"http://{ip}:{SCANNER_PORT}{chemin}", data=corps, headers={"X-Lidar": "1"})
    if mdp:
        q.add_header("Authorization", "Basic " + base64.b64encode(f"admin:{mdp}".encode()).decode())
    if typ:
        q.add_header("Content-Type", typ)
    try:
        with urllib.request.urlopen(q, timeout=delai) as r:
            return r.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise Protege("mot de passe du scanner refusé" if mdp else "le scanner demande encore son mot de passe") from None
        texte = e.read().decode(errors="replace")
        try:
            texte = json.loads(texte)["error"]
        except (ValueError, KeyError, TypeError):
            texte = f"{e.code} {texte[:100]}"
        raise RuntimeError(f"le scanner refuse : {texte}") from None
    except (OSError, http.client.HTTPException):
        raise RuntimeError(f"scanner injoignable à l'adresse {ip}") from None


def envoyer(ip, mdp):
    console.ecrire(f"Connexion au scanner {ip}")
    avant = json.loads(demander(ip, "/api/status", mdp))
    console.ecrire(f"Version actuelle : {avant['version']}")
    if avant["scan_busy"] or avant["ota_busy"]:
        raise RuntimeError("le scanner est occupé")
    binaire, info = (FIRMWARE / "firmware.bin").read_bytes(), firmware()
    b = "lidar2-" + os.urandom(12).hex()
    corps = (f'--{b}\r\nContent-Disposition: form-data; name="image"; filename="firmware.bin"\r\n'
             "Content-Type: application/octet-stream\r\n\r\n").encode() + binaire + f"\r\n--{b}--\r\n".encode()
    console.ecrire(f"Envoi de la version {info['version']} ({len(binaire) // 1024} Ko)")
    demander(ip, "/update", mdp, corps, f"multipart/form-data; boundary={b}", 120)
    console.ecrire("Firmware reçu, attente du redémarrage")
    fin = time.time() + 60
    while time.time() < fin:
        time.sleep(3)
        try:
            d = json.loads(demander(ip, "/api/status", mdp, delai=4))
        except (RuntimeError, ValueError):
            continue
        if d["uptime_s"] < 60:
            if d["version"] != info["version"]:
                raise RuntimeError(f"le scanner a redémarré en version {d['version']}, pas {info['version']}")
            return f"le scanner a redémarré en version {d['version']} (avant : {avant['version']})"
    raise RuntimeError("envoyé, mais le scanner n'a pas répondu après son redémarrage")


class Scanner:
    """Le scanner vu de la station : adresse, état suivi en direct, commandes."""
    FICHE = BASE / "scanner.json"
    CHAMPS = ("version", "state", "progress_pct", "remaining_s", "error", "scan_busy", "ota_busy",
              "vin_v", "hw_lidar_ok", "hw_lidar_warn", "imu_shock", "dir")
    COMMANDES = ("start", "stop", "estop")

    def __init__(self):
        self.vu = 0.0                   # dernière visite de la page : sans elle, pas de suivi
        self.reveil = threading.Event()
        self.etat = {"lien": "attente"}
        self.rates = 0
        self.reglages = None

    def ip(self):
        try:
            return json.loads(self.FICHE.read_text())["ip"]
        except (OSError, ValueError, KeyError):
            return SCANNER or rec.source or ""

    def adresse(self, texte):
        m = re.fullmatch(r"(?:https?://)?([\d.]+)(?::80)?/?", texte.strip())
        try:
            ip = ipaddress.IPv4Address(m[1] if m else "")
        except ValueError:
            raise ValueError("adresse incorrecte, attendue du type 192.168.1.35") from None
        if not ip.is_private or ip.is_loopback:
            raise ValueError("l'adresse du scanner doit être sur le réseau local")
        self.FICHE.write_text(json.dumps({"ip": str(ip)}))
        self.etat, self.rates, self.reglages = {"lien": "attente"}, 0, None
        self.reveil.set()

    def vue(self):
        self.vu = time.time()
        ip = self.ip()
        return {"ip": ip, **(self.etat if ip else {"lien": "sans"})}

    def suivre(self):
        tour = 0
        while True:
            self.reveil.wait(1.5)
            self.reveil.clear()
            ip = self.ip()
            envoi = tache["nom"] == "Envoi" and tache["etat"] == "en cours"
            if not ip or envoi or time.time() - self.vu > 10:
                continue
            try:
                d = json.loads(demander(ip, "/api/status", delai=3))
                if self.reglages is None or tour % 10 == 0:
                    self.reglages = json.loads(demander(ip, "/api/settings", delai=3))
                tour += 1
                neuf = {"lien": "ok", **{k: d.get(k) for k in self.CHAMPS},
                        "vitesse": self.reglages["scan_speed_deg_s"], "angle": self.reglages["scan_end_deg"]}
                self.rates = 0
            except Protege:
                neuf, self.rates = {"lien": "protege"}, 0
            except (RuntimeError, ValueError, KeyError, TypeError):
                self.rates += 1         # une réponse manquée arrive
                if self.rates < 3:
                    continue
                neuf = {"lien": "absent"}
            if ip == self.ip():
                self.etat = neuf

    def commander(self, action, d):
        ip = self.ip()
        if action == "adresse":
            return self.adresse(d["ip"])
        if not ip:
            raise ValueError("indiquez d'abord l'adresse du scanner")
        if tache["nom"] == "Envoi" and tache["etat"] == "en cours" and action != "estop":
            raise ValueError("mise à jour du scanner en cours")
        try:
            if action == "vitesse":
                v = float(d["vitesse"])
                self.reglages = json.loads(demander(ip, "/api/settings", corps=f"speed={v}".encode(), delai=5))
            elif action in self.COMMANDES:
                if action == "start":
                    self.viser_ici(ip)
                demander(ip, f"/api/command?cmd={action}", corps=b"", delai=5)
            else:
                raise ValueError("commande inconnue")
        except RuntimeError as e:
            raise ValueError(str(e)) from None
        finally:
            self.reveil.set()

    def viser_ici(self, ip):
        """Un scan lancé d'ici doit arriver ici, même si le scanner visait une autre machine."""
        h = json.loads(demander(ip, "/api/host", delai=5))
        if h["udp_port"] != UDP_PORT:
            raise ValueError(f"le scanner envoie sur le port {h['udp_port']}, la station écoute le {UDP_PORT}")
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect((ip, 9))          # aucun paquet : donne seulement l'adresse locale utilisée
            ici = s.getsockname()[0]
        if h["udp_host"] != ici:
            demander(ip, "/api/host", corps=f"udp_host={ici}".encode(), delai=5)
            print(f"scanner {ip} : station de réception {h['udp_host']} -> {ici}", flush=True)


scanner = Scanner()


def dossier_de(cat):
    """Dossier d'une catégorie existante, ou ValueError."""
    if cat == "":
        return SCANS
    if not isinstance(cat, str) or not CAT.match(cat) or not (SCANS / cat).is_dir():
        raise ValueError("catégorie introuvable")
    return SCANS / cat


def fichier(ident, ext=None):
    """`nom` ou `catégorie/nom` vers un fichier existant, sinon None."""
    cat, _, nom = ident.rpartition("/")
    if not NOM.match(nom) or (ext and not nom.endswith(ext)):
        return None
    try:
        p = dossier_de(cat) / nom
    except ValueError:
        return None
    return p if p.is_file() else None


def pris(dossier, nom):
    return any(f.stem == nom for f in dossier.iterdir() if f.is_file())


def libre(dossier, nom):
    base, n = nom, 2
    while pris(dossier, nom):
        nom, n = f"{base}_{n}", n + 1
    return nom


def deplacer(p, dossier, nom):
    """Déplace un scan et sa fiche. Le nom doit être libre."""
    for ext in (".json", ".npz"):           # notes et mesures brutes
        fiche = p.with_suffix(ext)
        if p.suffix == ".pcd" and fiche.exists():
            fiche.rename(dossier / f"{nom}{ext}")
    p.rename(dossier / f"{nom}{p.suffix}")


def categories():
    return sorted((d.name for d in SCANS.iterdir() if d.is_dir() and CAT.match(d.name)), key=str.casefold)


def reception():
    try:
        cat = json.loads(RECEPTION.read_text())["categorie"]
        dossier_de(cat)
        return cat
    except (OSError, ValueError, KeyError):
        return ""


def releve():
    """Relevé guidé en cours, ou None. Les positions disparues de la catégorie sont oubliées."""
    try:
        r = json.loads(RELEVE.read_text())
        dossier = dossier_de(r["cat"])
    except (OSError, ValueError, KeyError):
        return None
    r["positions"] = [p for p in r["positions"] if (dossier / p["nom"]).is_file()]
    return r


def controler(cat, nom):
    """Place la dernière position par rapport aux précédentes et dit si elle se raccordera."""
    from lidar_host.postprocess import align

    with disque:
        r = releve()
        if not r or r["cat"] != cat or all(p["nom"] != nom for p in r["positions"]):
            return "position retirée du relevé"
        n = next(i for i, p in enumerate(r["positions"]) if p["nom"] == nom)
        avant = [p for p in r["positions"][:n] if p.get("pose")]
        nuages = [o3d.io.read_point_cloud(str(SCANS / cat / p["nom"])) for p in (*avant, r["positions"][n])]
    if not avant:
        res = {"avis": "reference", "pose": np.eye(4).tolist()}
        msg = f"position {n + 1} enregistrée, elle sert de référence"
    else:
        ref = o3d.geometry.PointCloud()
        for p, c in zip(avant, nuages):
            ref += c.transform(np.array(p["pose"]))
        pose, rec_, ecart, ambigu = align(nuages[-1], ref)
        avis = "insuffisant" if rec_ < 0.4 else "ambigu" if ambigu else "juste" if rec_ < 0.5 else "bon"
        res = {"avis": avis, "recouvrement": round(rec_ * 100), "ecart_cm": round(ecart * 100, 1)}
        if avis in ("bon", "juste"):
            res["pose"] = pose.tolist()
            res["distance"] = round(float(np.linalg.norm(pose[:2, 3])), 2)
        msg = f"position {n + 1}, {res['recouvrement']} % en commun avec les précédentes" + {
            "bon": "", "juste": " : c'est juste assez", "insuffisant": " : pas assez, elle est à refaire",
            "ambigu": " : deux orientations conviennent, elle est à refaire plus près d'un détail reconnaissable"}[avis]
    with disque:
        r = releve()
        for p in r["positions"] if r and r["cat"] == cat else []:
            if p["nom"] == nom:
                p.update(res)
                RELEVE.write_text(json.dumps(r))
    return msg


def guider(d):
    """Relevé guidé : commencer, refaire la dernière position, terminer."""
    action, r = d["action"], releve()
    if action == "commencer":
        if r:
            raise ValueError("un relevé est déjà en cours")
        classer({"action": "creer", "nouveau": d["nom"]})
        RELEVE.write_text(json.dumps({"cat": " ".join(d["nom"].split()), "positions": []}))
    elif not r:
        raise ValueError("aucun relevé en cours")
    elif action == "refaire":
        if not r["positions"]:
            raise ValueError("aucune position à refaire")
        jeter(SCANS / r["cat"] / r["positions"].pop()["nom"])
        RELEVE.write_text(json.dumps(r))
    elif action == "terminer":
        RELEVE.unlink()
    else:
        raise ValueError("action inconnue")


def calibrer(p):
    brut = p.with_suffix(".npz")
    r = calibrate.estimer(calibrate.charger_brut(brut), Calibration.load(CALIB))
    fiche = p.with_suffix(".json")
    r["essai"] = bool(fiche.exists() and json.loads(fiche.read_text()).get("essai"))
    r["scan"] = p.stem
    PROPOSITION.write_text(json.dumps(r))
    return "calibration calculée"


def recalculer(p):
    """Nuage refait avec la calibration actuelle, dans un nouveau fichier."""
    b, c = calibrate.charger_brut(p.with_suffix(".npz")), Calibration.load(CALIB)
    if b["gravite"] is not None:
        c.set_gravity(tuple(b["gravite"]))
    nuage = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(polar_to_cartesian(b["rho"], b["theta"], b["psi"], c)))
    with disque:
        nom = libre(p.parent, p.stem + "_recalcule")
        tmp = SCANS / f".{nom}.pcd"
        if not o3d.io.write_point_cloud(str(tmp), nuage):
            raise RuntimeError("écriture impossible")
        for ext in (".json", ".npz"):
            if p.with_suffix(ext).exists():
                shutil.copyfile(p.with_suffix(ext), p.parent / f"{nom}{ext}")
        tmp.rename(p.parent / f"{nom}.pcd")
    return f"{nom}.pcd"


def calibration(d=None):
    """Sans argument : ce que montre la page. Sinon applique ou annule."""
    lire = lambda f: json.loads(f.read_text()) if f.exists() else None
    brut = lire(CALIB) or {}
    if d is None:
        lev = brut.get("lever_arm_mm", {})
        return {"tx": lev.get("tx", 0.0), "ty": lev.get("ty", 0.0), "theta": brut.get("theta_offset_deg", 0.0),
                "proposee": lire(PROPOSITION), "precedente": PRECEDENTE.exists()}

    def ecrire(texte):
        tmp = CALIB.with_suffix(".tmp")
        tmp.write_text(texte)
        tmp.replace(CALIB)

    if d["action"] == "appliquer":
        p = lire(PROPOSITION)
        if not p:
            raise ValueError("aucune calibration à appliquer")
        if p["essai"]:
            raise ValueError("ce scan est fictif : il ne dit rien de votre montage")
        PRECEDENTE.write_text(json.dumps(brut))
        brut["lever_arm_mm"] = {"tz": 0.0, **brut.get("lever_arm_mm", {}), "tx": p["tx"], "ty": p["ty"]}
        brut["theta_offset_deg"] = p["theta"]
        ecrire(json.dumps(brut, indent=2, ensure_ascii=False) + "\n")
        PROPOSITION.unlink()
    elif d["action"] == "revenir":
        if not PRECEDENTE.exists():
            raise ValueError("aucune calibration précédente")
        ecrire(json.dumps(lire(PRECEDENTE), indent=2, ensure_ascii=False) + "\n")
        PRECEDENTE.unlink()
    elif d["action"] == "oublier":
        PROPOSITION.unlink(missing_ok=True)
    else:
        raise ValueError("action inconnue")


def propre(nom):
    return re.sub(r"[^\w-]+", "_", nom.strip()).strip("_")[:60]


def jeter(p):
    d = CORBEILLE / f"{time.time_ns()}"
    d.mkdir(parents=True)
    (d / "origine").write_text(json.dumps({"cat": "" if p.parent == SCANS else p.parent.name, "nom": p.name, "date": time.time()}))
    deplacer(p, d, p.stem)


def corbeille(purge=False):
    out = []
    for d in sorted(CORBEILLE.iterdir(), reverse=True) if CORBEILLE.is_dir() else []:
        try:
            o = json.loads((d / "origine").read_text())
        except (OSError, ValueError):
            continue
        if purge and time.time() - o["date"] > GARDE_J * 86400:
            shutil.rmtree(d)
            continue
        out.append({"id": d.name, **o})
    return out


def ranger(d):
    """Actions sur les scans. Lève ValueError avec un message lisible."""
    action = d["action"]
    if action in ("restaurer", "vider"):
        for o in corbeille():
            if action == "vider":
                shutil.rmtree(CORBEILLE / o["id"])
            elif o["id"] == d["id"]:
                dossier = SCANS / o["cat"]
                dossier.mkdir(exist_ok=True)
                p = CORBEILLE / o["id"] / o["nom"]
                deplacer(p, dossier, libre(dossier, p.stem))
                shutil.rmtree(p.parent)
        return
    ps = [fichier(i) for i in d["scans"]]
    if not ps or None in ps:
        raise ValueError("scan introuvable, la page va se mettre à jour")
    if action == "renommer":
        nom = propre(d["nouveau"])
        if not nom:
            raise ValueError("nom vide")
        if pris(ps[0].parent, nom):
            raise ValueError("ce nom est déjà pris dans cette catégorie")
        deplacer(ps[0], ps[0].parent, nom)
    elif action == "deplacer":
        dossier = dossier_de(d["categorie"])
        ps = [p for p in ps if p.parent != dossier]
        # Tout est vérifié avant de bouger quoi que ce soit.
        for p in ps:
            if pris(dossier, p.stem):
                raise ValueError(f"{p.stem} existe déjà dans la catégorie d'arrivée : renommez-le d'abord")
        for p in ps:
            deplacer(p, dossier, p.stem)
    elif action == "supprimer":
        for p in ps:
            jeter(p)
    else:
        raise ValueError("action inconnue")


def classer(d):
    """Actions sur les catégories."""
    action, cat = d["action"], d.get("nom", "")
    if action in ("creer", "renommer"):
        nom = " ".join(d["nouveau"].split())
        if not CAT.match(nom):
            raise ValueError("nom refusé : lettres, chiffres, espaces et tirets seulement, 50 caractères au plus")
        if any(c.casefold() == nom.casefold() and c != cat for c in categories()) or nom == cat:
            raise ValueError("cette catégorie existe déjà")
    if action == "creer":
        (SCANS / nom).mkdir()
        return
    dossier, active, guide = dossier_de(cat), reception(), releve()
    if guide and guide["cat"] == cat and action in ("renommer", "supprimer"):
        raise ValueError("un relevé est en cours dans cette catégorie : terminez-le d'abord")
    if action == "recevoir":
        RECEPTION.write_text(json.dumps({"categorie": cat}))
        return
    if dossier == SCANS:
        raise ValueError("« Sans catégorie » ne se modifie pas")
    if action == "renommer":
        dossier.rename(SCANS / nom)
        if active == cat:
            RECEPTION.write_text(json.dumps({"categorie": nom}))
    elif action == "supprimer":
        # Les scans ne sont pas supprimés : ils reviennent dans « Sans catégorie ».
        for p in [f for f in dossier.iterdir() if NOM.match(f.name)]:
            deplacer(p, SCANS, libre(SCANS, p.stem))
        dossier.rmdir()
    else:
        raise ValueError("action inconnue")


def liste():
    out = []
    for cat in ["", *categories()]:
        for p in (SCANS / cat).iterdir():
            if not NOM.match(p.name) or not p.is_file():
                continue
            j = p.with_suffix(".json")
            info = json.loads(j.read_text()) if p.suffix == ".pcd" and j.exists() else {}
            info["brut"] = p.suffix == ".pcd" and p.with_suffix(".npz").exists()
            out.append({"id": f"{cat}/{p.name}" if cat else p.name, "cat": cat, "nom": p.name,
                        "octets": p.stat().st_size, "date": p.stat().st_mtime, **info})
    return sorted(out, key=lambda s: -s["date"])


def geometrie(p):
    """Entête (2 entiers : sommets, triangles) puis positions et indices."""
    if p.suffix == ".ply":
        m = o3d.io.read_triangle_mesh(str(p))
        v, t = np.asarray(m.vertices, "<f4"), np.asarray(m.triangles, "<u4")
    else:
        v, t = np.asarray(o3d.io.read_point_cloud(str(p)).points, "<f4"), np.empty((0, 3), "<u4")
        if len(v) > 1_500_000:
            v = v[:: len(v) // 1_500_000 + 1]
    return np.array([len(v), len(t)], "<u4").tobytes() + v.tobytes() + t.tobytes()


plans = {}                       # dernière coupe calculée, que l'aperçu et les fichiers partagent


def plan_de(p, h):
    cle = (str(p), p.stat().st_mtime_ns, h)
    with conversion:
        if cle not in plans:
            if p.suffix == ".ply":
                m = o3d.io.read_triangle_mesh(str(p))
                v = np.asarray(m.sample_points_uniformly(400_000).points) if len(m.triangles) else np.empty((0, 3))
            else:
                v = np.asarray(o3d.io.read_point_cloud(str(p)).points)
            if len(v) < 100:
                raise ValueError("fichier vide")
            plans.clear()
            plans[cle] = plan.coupe(v, h)
        return plans[cle]


FORMATS = {".pcd": ("pcd", "ply", "xyz"), ".ply": ("ply", "glb", "stl", "obj")}
conversion = threading.Lock()


def exporter(p, fmt):
    """Contenu du scan dans un autre format. Rien n'est gardé sur le disque."""
    if p.suffix[1:] == fmt:
        return p.read_bytes()
    with conversion, tempfile.TemporaryDirectory() as d:
        out = Path(d) / f"scan.{fmt}"
        if p.suffix == ".pcd":
            ok = o3d.io.write_point_cloud(str(out), o3d.io.read_point_cloud(str(p)))
        else:
            m = o3d.io.read_triangle_mesh(str(p))
            if fmt in ("glb", "obj"):   # Y vers le haut par convention ; Blender fait l'inverse à l'import
                m.rotate(np.array([[1., 0, 0], [0, 0, 1], [0, -1, 0]]), center=(0, 0, 0))
            m.compute_triangle_normals()
            m.compute_vertex_normals()
            ok = o3d.io.write_triangle_mesh(str(out), m)
        if not ok:
            raise RuntimeError("conversion impossible")
        return out.read_bytes()


def rangement():
    with disque:
        return {"scans": liste(), "categories": categories(), "reception": reception(), "releve": releve(), "calibration": calibration(), "corbeille": corbeille()}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def rep(self, corps, typ="application/json", code=200, **h):
        if not isinstance(corps, bytes):
            corps = json.dumps(corps).encode()
        self.send_response(code)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store")
        for k, v in h.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        self.wfile.write(corps)

    def do_GET(self):
        u = unquote(self.path.split("?")[0])
        if u == "/":
            return self.rep((WEB / "index.html").read_bytes(), "text/html; charset=utf-8")
        if u == "/three.min.js":
            return self.rep((WEB / "three.min.js").read_bytes(), "text/javascript")
        if u == "/firmware.bin" and firmware():
            return self.rep((FIRMWARE / "firmware.bin").read_bytes(), "application/octet-stream")
        if u == "/api/etat":
            return self.rep({"points": len(rec.acc), "serie": rec.direct[0], "perdus": rec.acc.dropped, "dernier": rec.dernier,
                             "maintenant": time.time(), "source": rec.source, "message": rec.message,
                             "tache": tache, "firmware": firmware(), "scanner": scanner.vue(), **rangement()})
        if u == "/direct":
            q = parse_qs(urlsplit(self.path).query)
            try:
                return self.rep(rec.suite(*(int(q.get(k, ["0"])[0]) for k in ("serie", "n"))), "application/octet-stream")
            except ValueError:
                return self.rep({"erreur": "demande incorrecte"}, code=400)
        if u == "/api/console":
            q = parse_qs(urlsplit(self.path).query)
            try:
                n = [int(q.get(k, ["0"])[0]) for k in ("passage", "n")]
            except ValueError:
                return self.rep({"erreur": "demande incorrecte"}, code=400)
            return self.rep({**console.depuis(*n), "actif": tache["etat"] == "en cours" and tache["nom"] in ("Compilation", "Envoi")})
        m = re.match(r"^/plan/(dxf|pdf|json)/(.+)$", u)
        if m:
            p = fichier(m[2])
            try:
                h = float(parse_qs(urlsplit(self.path).query).get("h", ["1.2"])[0])
                if not p or not 0 < h < 20:
                    raise ValueError("demande incorrecte")
                pl = plan_de(p, round(h, 2))
            except ValueError as e:
                return self.rep({"erreur": str(e)}, code=400)
            if m[1] == "json":
                return self.rep({"murs": np.round(pl["murs"], 3).tolist(), "points": np.round(pl["points"], 3).tolist(),
                                 "cotes": [round(plan.cote(s), 3) for s in pl["murs"]], "hauteur": pl["hauteur"], "echelle": plan.pdf(pl, "")[1]})
            corps = plan.dxf(pl) if m[1] == "dxf" else plan.pdf(pl, p.stem)[0]
            return self.rep(corps, "application/pdf" if m[1] == "pdf" else "application/dxf",
                            Content_Disposition="attachment; filename*=UTF-8''" + quote(f"{p.stem}_plan.{m[1]}"))
        m = re.match(r"^/export/(\w+)/(.+)$", u)
        if m:
            p = fichier(m[2])
            if not p or m[1] not in FORMATS[p.suffix]:
                return self.rep({"erreur": "introuvable"}, code=404)
            try:
                corps = exporter(p, m[1])
            except RuntimeError as e:
                return self.rep({"erreur": str(e)}, code=500)
            return self.rep(corps, "application/octet-stream",
                            Content_Disposition="attachment; filename*=UTF-8''" + quote(f"{p.stem}.{m[1]}"))
        m = re.match(r"^/(vue|fichier)/(.+)$", u)
        p = fichier(m[2]) if m else None
        if not p:
            return self.rep({"erreur": "introuvable"}, code=404)
        if m[1] == "vue":
            return self.rep(geometrie(p), "application/octet-stream")
        return self.rep(p.read_bytes(), "application/octet-stream",
                        Content_Disposition="attachment; filename*=UTF-8''" + quote(p.name))

    def do_POST(self):
        # En-tête exigé : une autre page web ne peut pas déclencher de calcul.
        if self.headers.get("X-Lidar") != "1":
            return self.rep({"erreur": "refusé"}, code=403)
        try:
            d = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 20000)))
            if self.path == "/api/firmware/compiler":
                return self.fin(en_tache("Compilation", avec_console("Compilation du firmware", compiler)))
            if self.path == "/api/firmware/envoyer":
                ip = scanner.ip()
                if not ip or not firmware():
                    return self.rep({"erreur": "aucun firmware compilé" if ip else "indiquez d'abord l'adresse du scanner"}, code=400)
                if scanner.etat.get("scan_busy"):
                    return self.rep({"erreur": "un scan est en cours"}, code=400)
                if not isinstance(d.get("mdp", ""), str):
                    raise ValueError
                return self.fin(en_tache("Envoi", avec_console("Envoi au scanner", envoyer), ip, d.get("mdp", "")))
            if self.path == "/api/scanner":
                try:
                    scanner.commander(d["action"], d)
                except (ValueError, OSError) as e:
                    return self.rep({"erreur": str(e)}, code=400)
                return self.rep({"ok": True})
            if self.path in ("/api/scans", "/api/categories", "/api/releve", "/api/calibration"):
                if not verrou.acquire(blocking=False):   # un calcul lit peut-être ces fichiers
                    return self.fin(False)
                try:
                    with disque:
                        {"/api/scans": ranger, "/api/categories": classer, "/api/releve": guider,
                         "/api/calibration": calibration}[self.path](d)
                except (ValueError, OSError) as e:
                    return self.rep({"erreur": str(e)}, code=400)
                finally:
                    verrou.release()
                return self.rep({"ok": True})
            noms = d["scans"]
            ps = [fichier(n, None if self.path == "/api/nettoyer" else ".pcd") for n in noms]
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.rep({"erreur": "demande invalide"}, code=400)
        if not ps or None in ps:
            return self.rep({"erreur": "scan introuvable"}, code=400)
        if len({p.parent for p in ps}) > 1:
            return self.rep({"erreur": "les scans doivent être dans la même catégorie"}, code=400)
        if self.path == "/api/assembler" and len(ps) >= 2:
            s = time.strftime("assemblage_%Y-%m-%d_%Hh%M%S.pcd")
            ok = lancer("Assemblage", [str(BIN / "lidar-register"), *map(str, ps)], ps[0].parent, s)
        elif self.path == "/api/mailler" and len(ps) == 1:
            ok = lancer("Maillage", [str(BIN / "lidar-mesh"), str(ps[0])], ps[0].parent, libre(ps[0].parent, ps[0].stem + "_maillage") + ".ply")
        elif self.path in ("/api/calibrer", "/api/recalculer") and len(ps) == 1:
            if not ps[0].with_suffix(".npz").exists():
                return self.rep({"erreur": "ce scan n'a pas gardé ses mesures brutes"}, code=400)
            ok = en_tache("Calibration", calibrer, ps[0]) if self.path == "/api/calibrer" else en_tache("Nouveau calcul", recalculer, ps[0])
        elif self.path == "/api/nettoyer" and len(ps) == 1 and d.get("niveau", "normal") in ("leger", "normal", "fort"):
            ok = lancer("Nettoyage", [str(BIN / "lidar-clean"), str(ps[0]), "--niveau", d.get("niveau", "normal")], ps[0].parent,
                        libre(ps[0].parent, ps[0].stem + "_net") + ps[0].suffix)
        else:
            return self.rep({"erreur": "sélection invalide"}, code=400)
        return self.fin(ok)

    def fin(self, ok):
        return self.rep({"ok": ok}) if ok else self.rep({"erreur": "une tâche est déjà en cours"}, code=409)


if __name__ == "__main__":
    SCANS.mkdir(parents=True, exist_ok=True)
    for f in SCANS.glob(".*"):
        if f.is_file():
            f.unlink()      # restes d'un calcul interrompu

    def menage():
        while True:
            with disque:
                corbeille(purge=True)
            time.sleep(6 * 3600)

    threading.Thread(target=menage, daemon=True).start()
    threading.Thread(target=rec.ecouter, daemon=True).start()
    threading.Thread(target=scanner.suivre, daemon=True).start()
    print(f"UDP {UDP_PORT}, page web {HTTP_PORT}, scans dans {SCANS}", flush=True)
    ThreadingHTTPServer(("", HTTP_PORT), H).serve_forever()
