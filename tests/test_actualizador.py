"""Actualizador: revisar (PIker, Pi-hole, apps, sistema), instalar en automatico, trabajos con systemd-run y rutas."""
import configparser
import json
import os
import subprocess
import tempfile
import unittest

from piker import actualizador, config, trabajos
from tests import test_api


class R:
    def __init__(self, rc=0, out="", err=""):
        self.returncode, self.stdout, self.stderr = rc, out, err


def cfg(**kw):
    cp = configparser.ConfigParser()
    cp.read_dict({"actualizar": {k: str(v) for k, v in kw.items()}})
    return cp


PIHOLE_V = "  Core version is v6.0.5 (Latest: v6.1)\n  Web version is v6.0 (Latest: v6.0)\n  FTL version is v6.0.4 (Latest: v6.1)\n"
APT_LIST = "Listing...\nlibc6/stable 2.36 arm64 [upgradable from: 2.35]\nbash/stable 5.2 arm64 [upgradable from: 5.1]\n"


def falso(registro, rc_apps=0):
    def run(cmd, **kw):
        registro.append(cmd)
        if cmd[:2] == ["pihole", "-v"]:
            return R(0, PIHOLE_V)
        if cmd[:2] == ["flatpak", "remote-ls"]:
            return R(rc_apps, "app.legcord.Legcord\tLegcord\norg.videolan.VLC\tVLC\n", "" if rc_apps == 0 else "fallo de red")
        if cmd[:2] == ["apt", "list"]:
            return R(0, APT_LIST)
        if cmd[0] == "git" and "rev-parse" in cmd:
            return R(0, "abc1234")
        if cmd[0] == "git" and "rev-list" in cmd:
            return R(0, "3")
        if cmd[0] == "git" and "log" in cmd:
            return R(0, "Arregla el reloj\nNueva pestaña")
        return R(0, "ok")
    return run


def todo_instalado(n):
    return "/usr/bin/" + n


class Revisar(unittest.TestCase):
    def test_encuentra_las_cuatro_cosas(self):
        items, avisos = actualizador.revisar(cfg(), falso([]), todo_instalado)
        self.assertEqual([i["id"] for i in items], ["piker", "pihole", "apps", "sistema"])
        d = {i["id"]: i for i in items}
        self.assertIn("3 cambio(s)", d["piker"]["detalle"])
        self.assertIn("Core 6.0.5 -> 6.1", d["pihole"]["detalle"])
        self.assertNotIn("Web", d["pihole"]["detalle"])                       # Web ya esta al dia
        self.assertEqual((d["apps"]["cuantos"], d["apps"]["detalle"]), (2, "Legcord, VLC"))
        self.assertEqual(d["sistema"]["cuantos"], 2)
        self.assertEqual(avisos, [])

    def test_solo_los_componentes_pedidos(self):
        items, _ = actualizador.revisar(cfg(componentes="apps"), falso([]), todo_instalado)
        self.assertEqual([i["id"] for i in items], ["apps"])

    def test_sin_pihole_ni_flatpak_no_hay_nada_que_mirar(self):
        items, _ = actualizador.revisar(cfg(), falso([]), lambda n: None if n in ("pihole", "flatpak") else "/usr/bin/" + n)
        self.assertEqual([i["id"] for i in items], ["piker", "sistema"])

    def test_fallo_de_red_se_avisa_y_no_rompe(self):
        items, avisos = actualizador.revisar(cfg(componentes="apps"), falso([], rc_apps=1), todo_instalado)
        self.assertEqual(items, [])
        self.assertTrue(any("Flathub" in a for a in avisos))

    def test_una_comprobacion_que_explota_no_tumba_las_demas(self):
        def run(cmd, **kw):
            if cmd[0] == "pihole":
                raise RuntimeError("x")
            return falso([])(cmd, **kw)
        items, avisos = actualizador.revisar(cfg(), run, todo_instalado)
        self.assertIn("apps", [i["id"] for i in items])
        self.assertTrue(any("Pi-hole" in a for a in avisos))


class Aplicar(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-act-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        self.env = {"PIKER_STATE_DIR": self.d}

    def test_ciclo_automatico_instala_todo_y_apunta_el_progreso(self):
        reg, reinicios = [], []
        d = actualizador.ciclo(cfg(automatico="true"), self.env, False, falso(reg), todo_instalado, reiniciar=lambda: reinicios.append(1))
        self.assertEqual(d["fase"], "al_dia")
        self.assertEqual([i["estado"] for i in d["items"]], ["hecho"] * 4)
        cmds = [" ".join(c) for c in reg]
        self.assertTrue(any(c.startswith("pihole -up") for c in cmds))
        self.assertTrue(any(c.startswith("flatpak update -y --noninteractive") for c in cmds))
        self.assertTrue(any("apt-get -y" in c and "upgrade" in c for c in cmds))
        self.assertEqual(reinicios, [])                                       # git dijo «abc1234» antes y despues: no cambio, no hay que reiniciar
        self.assertEqual(actualizador.leer(self.env)["fase"], "al_dia")

    def test_sin_automatico_solo_avisa(self):
        reg = []
        d = actualizador.ciclo(cfg(automatico="false"), self.env, False, falso(reg), todo_instalado)
        self.assertEqual(d["fase"], "pendiente")
        self.assertEqual({i["estado"] for i in d["items"]}, {"pendiente"})
        self.assertFalse(any(c[:2] == ["pihole", "-up"] or c[:2] == ["flatpak", "update"] for c in reg))

    def test_aplicar_a_peticion_aunque_no_sea_automatico(self):
        reg = []
        d = actualizador.ciclo(cfg(automatico="false", componentes="apps"), self.env, True, falso(reg), todo_instalado)
        self.assertEqual(d["items"][0]["estado"], "hecho")

    def test_un_fallo_deja_fase_error_pero_sigue_con_el_resto(self):
        def run(cmd, **kw):
            if cmd[:2] == ["pihole", "-up"]:
                return R(1, "", "no pude")
            return falso([])(cmd, **kw)
        d = actualizador.ciclo(cfg(componentes="pihole,apps"), self.env, False, run, todo_instalado)
        self.assertEqual(d["fase"], "error")
        self.assertEqual([i["estado"] for i in d["items"]], ["error", "hecho"])
        self.assertIn("falló", d["items"][0]["msg"])

    def test_piker_reinicia_el_servicio_al_final_si_cambio_de_version(self):
        versiones = iter(["aaa1111", "aaa1111", "bbb2222"])
        reinicios = []

        def run(cmd, **kw):
            if cmd[0] == "git" and "rev-parse" in cmd:
                try:
                    return R(0, next(versiones))
                except StopIteration:
                    return R(0, "bbb2222")
            return falso([])(cmd, **kw)
        # hay_actualizacion consume una version; update() consume dos (antes y despues)
        d = actualizador.ciclo(cfg(componentes="piker"), self.env, False, run, todo_instalado, reiniciar=lambda: reinicios.append(1))
        self.assertEqual(d["items"][0]["estado"], "hecho")
        self.assertEqual(reinicios, [1])

    def test_nada_pendiente(self):
        d = actualizador.ciclo(cfg(componentes="pihole"), self.env, False, lambda c, **k: R(0, "Core version is v6.1 (Latest: v6.1)"), todo_instalado)
        self.assertEqual((d["fase"], d["items"]), ("al_dia", []))


class Programar(unittest.TestCase):
    def setUp(self):
        actualizador.LANZADO["t"] = None

    def test_lanza_al_arrancar_y_luego_cada_revisar_min(self):
        llamadas = []
        f = lambda aplicar, env=None: (llamadas.append(aplicar) or (True, "ok"))
        a = actualizador.ARRANQUE
        self.assertFalse(actualizador.programar(cfg(revisar_min=30), None, a + 10, f))        # aun es pronto
        self.assertTrue(actualizador.programar(cfg(revisar_min=30), None, a + 31, f))
        self.assertFalse(actualizador.programar(cfg(revisar_min=30), None, a + 60, f))
        self.assertFalse(actualizador.programar(cfg(revisar_min=30), None, a + 31 + 29 * 60, f))
        self.assertTrue(actualizador.programar(cfg(revisar_min=30), None, a + 31 + 30 * 60, f))
        self.assertEqual(llamadas, [False, False])

    def test_sin_componentes_no_hace_nada(self):
        self.assertFalse(actualizador.programar(cfg(componentes="ninguno"), None, actualizador.ARRANQUE + 999, lambda *a, **k: (True, "")))


class Trabajos(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-tr-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        self.env = {"PIKER_STATE_DIR": self.d}

    def test_lanzar_usa_systemd_run_y_el_envoltorio(self):
        vistos = []
        ok, _ = trabajos.lanzar("actualizar", ["python3", "-m", "piker.actualizador", "ciclo"], self.env, lambda c, **k: (vistos.append(c) or R(0)))
        self.assertTrue(ok)
        c = vistos[0]
        self.assertEqual(c[0], "systemd-run")
        self.assertIn("--unit=piker-trabajo-actualizar", c)
        self.assertIn("--collect", c)
        self.assertEqual(c[c.index("--") + 1:], ["python3", "-m", "piker.actualizador", "ciclo"])
        self.assertEqual(config.read_json(os.path.join(self.d, "trabajo-actualizar.json"))["estado"], "en_marcha")

    def test_no_lanza_dos_a_la_vez(self):
        run = lambda c, **k: R(0, "active\n") if c[0] == "systemctl" else R(0)
        self.assertTrue(trabajos.lanzar("x", ["true"], self.env, run)[0])
        ok, msg = trabajos.lanzar("x", ["true"], self.env, run)
        self.assertFalse(ok)
        self.assertIn("ya hay", msg)

    def test_si_systemd_run_falla_no_deja_el_trabajo_en_marcha(self):
        ok, msg = trabajos.lanzar("x", ["true"], self.env, lambda c, **k: R(1, "", "no hay systemd"))
        self.assertFalse(ok)
        self.assertEqual(trabajos.estado("x", self.env)["estado"], "nada")

    def test_un_trabajo_muerto_se_detecta(self):
        config.write_json(os.path.join(self.d, "trabajo-x.json"), {"estado": "en_marcha", "inicio": 1000})
        e = trabajos.estado("x", self.env, lambda c, **k: R(3, "inactive\n"), ahora=lambda: 5000)
        self.assertEqual(e["estado"], "error")

    def test_nombre_invalido(self):
        for malo in ("", "A", "a b", "../x", "x;y"):
            with self.assertRaises(ValueError):
                trabajos.estado(malo, self.env)

    def test_el_envoltorio_apunta_estado_y_registro(self):
        wrapper = os.path.join(os.path.dirname(__file__), "..", "bin", "piker-trabajo")
        env = dict(os.environ, PIKER_STATE_DIR=self.d)
        subprocess.run([wrapper, "prueba", "--", "bash", "-c", "echo hola; exit 3"], env=env, check=False)
        e = trabajos.estado("prueba", self.env, lambda c, **k: R(0, "inactive"))
        self.assertEqual((e["estado"], e["codigo"]), ("error", 3))
        self.assertIn("hola", e["registro"])
        subprocess.run([wrapper, "prueba", "--", "true"], env=env, check=True)
        self.assertEqual(trabajos.estado("prueba", self.env)["estado"], "ok")
        self.assertEqual(subprocess.run([wrapper, "MAL", "--", "true"], env=env).returncode, 2)


class Api(test_api.Api):
    def test_rutas(self):
        c, d = self.pedir("/api/actualizador")
        self.assertEqual(c, 200)
        self.assertEqual((d["fase"], d["pendientes"]), ("nunca", 0))
        self.assertTrue(d["ajustes"]["automatico"])
        self.assertEqual(self.pedir("/api/actualizador/revisar", "POST", {})[0], 403)          # exige X-Piker
        self.assertEqual(self.post("/api/actualizador/revisar", {})[0], 503)                    # sin systemd-run en las pruebas


if __name__ == "__main__":
    unittest.main()


class Vigia(unittest.TestCase):
    def setUp(self):
        import importlib.machinery
        import importlib.util
        ruta = os.path.join(os.path.dirname(__file__), "..", "bin", "piker-actualizador-aviso")
        loader = importlib.machinery.SourceFileLoader("aviso", ruta)
        spec = importlib.util.spec_from_loader("aviso", loader)
        self.m = importlib.util.module_from_spec(spec)
        loader.exec_module(self.m)
        self.t = [1000.0]
        self.abiertas, self.cerradas = [], []

        class Ventana:
            def __init__(s):
                s.viva = True

            def poll(s):
                return None if s.viva else 0
        self.Ventana = Ventana
        self.v = self.m.Vigia(lambda: (self.abiertas.append(1) or self.Ventana()), lambda w: self.cerradas.append(w), lambda: self.t[0])

    def estado(self, fase, items):
        return {"fase": fase, "items": items, "ajustes": {"abrir_panel": True}}

    PEND = [{"id": "apps", "detalle": "VLC", "estado": "pendiente"}]

    def test_abre_cuando_hay_algo_y_solo_una_vez(self):
        self.v.paso(self.estado("pendiente", self.PEND))
        self.v.paso(self.estado("aplicando", [dict(self.PEND[0], estado="aplicando")]))
        self.assertEqual(len(self.abiertas), 1)

    def test_no_abre_si_no_hay_nada(self):
        self.v.paso(self.estado("al_dia", []))
        self.assertEqual(self.abiertas, [])

    def test_se_cierra_sola_20_segundos_despues_de_acabar(self):
        self.v.paso(self.estado("aplicando", self.PEND))
        self.v.paso(self.estado("al_dia", [dict(self.PEND[0], estado="hecho")]))
        self.t[0] += 10
        self.v.paso(self.estado("al_dia", []))
        self.assertEqual(self.cerradas, [])
        self.t[0] += 15
        self.v.paso(self.estado("al_dia", []))
        self.assertEqual(len(self.cerradas), 1)

    def test_con_errores_no_se_cierra(self):
        self.v.paso(self.estado("aplicando", self.PEND))
        self.t[0] += 100
        self.v.paso(self.estado("error", [dict(self.PEND[0], estado="error")]))
        self.t[0] += 100
        self.v.paso(self.estado("error", [dict(self.PEND[0], estado="error")]))
        self.assertEqual(self.cerradas, [])

    def test_si_la_cierras_tu_no_vuelve_a_abrirla_para_lo_mismo(self):
        self.v.paso(self.estado("pendiente", self.PEND))
        self.v.ventana.viva = False
        self.v.paso(self.estado("pendiente", self.PEND))
        self.assertEqual(len(self.abiertas), 1)
        self.v.paso(self.estado("pendiente", [dict(self.PEND[0], detalle="VLC, Legcord")]))     # lista distinta: si
        self.assertEqual(len(self.abiertas), 2)

    def test_respeta_abrir_panel_false_y_servidor_caido(self):
        self.v.paso({"fase": "pendiente", "items": self.PEND, "ajustes": {"abrir_panel": False}})
        self.v.paso(None)
        self.assertEqual(self.abiertas, [])
