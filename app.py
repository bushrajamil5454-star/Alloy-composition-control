#!/usr/bin/env python3
"""
Compositional Control for Melting & Casting
Professional, bright & modern NiceGUI interface
"""

from nicegui import ui, app
from typing import Dict, List
import numpy as np
from dataclasses import dataclass


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class MasterAlloy:
    name: str
    composition: Dict[str, float]
    notes: str = ""

    def __post_init__(self):
        total = sum(self.composition.values())
        if abs(total - 100.0) > 0.5:
            factor = 100.0 / total
            self.composition = {k: v * factor for k, v in self.composition.items()}


COMMON_MASTERS: Dict[str, List[MasterAlloy]] = {
    "Aluminum": [
        MasterAlloy("Al-50Cu", {"Al": 50.0, "Cu": 50.0}, "Most common Cu hardener"),
        MasterAlloy("Al-33Cu", {"Al": 67.0, "Cu": 33.0}),
        MasterAlloy("Al-20Cu", {"Al": 80.0, "Cu": 20.0}),
        MasterAlloy("Al-50Si", {"Al": 50.0, "Si": 50.0}, "Common Si hardener"),
        MasterAlloy("Al-30Si", {"Al": 70.0, "Si": 30.0}),
        MasterAlloy("Al-20Si", {"Al": 80.0, "Si": 20.0}),
        MasterAlloy("Al-50Mg", {"Al": 50.0, "Mg": 50.0}, "High-Mg master"),
        MasterAlloy("Al-25Mg", {"Al": 75.0, "Mg": 25.0}),
        MasterAlloy("Al-20Mg", {"Al": 80.0, "Mg": 20.0}),
        MasterAlloy("Al-25Mn", {"Al": 75.0, "Mn": 25.0}),
        MasterAlloy("Al-10Mn", {"Al": 90.0, "Mn": 10.0}),
        MasterAlloy("Al-20Fe", {"Al": 80.0, "Fe": 20.0}),
        MasterAlloy("Al-10Fe", {"Al": 90.0, "Fe": 10.0}),
        MasterAlloy("Al-10Cr", {"Al": 90.0, "Cr": 10.0}),
        MasterAlloy("Al-5Ti", {"Al": 95.0, "Ti": 5.0}, "Grain refiner"),
        MasterAlloy("Al-10Ti", {"Al": 90.0, "Ti": 10.0}),
        MasterAlloy("Al-5Zr", {"Al": 95.0, "Zr": 5.0}),
        MasterAlloy("Al-10Ni", {"Al": 90.0, "Ni": 10.0}),
        MasterAlloy("Al-20Ni", {"Al": 80.0, "Ni": 20.0}),
        MasterAlloy("Al-10Sr", {"Al": 90.0, "Sr": 10.0}, "Modifier for Al-Si"),
        MasterAlloy("Al-5Be", {"Al": 95.0, "Be": 5.0}),
        MasterAlloy("Al-10Zn", {"Al": 90.0, "Zn": 10.0}),
        MasterAlloy("Al-50Zn", {"Al": 50.0, "Zn": 50.0}),
    ],
    "Copper": [
        MasterAlloy("Cu-30Ni", {"Cu": 70.0, "Ni": 30.0}),
        MasterAlloy("Cu-50Ni", {"Cu": 50.0, "Ni": 50.0}),
        MasterAlloy("Cu-10P", {"Cu": 90.0, "P": 10.0}, "Deoxidiser"),
        MasterAlloy("Cu-15P", {"Cu": 85.0, "P": 15.0}),
        MasterAlloy("Cu-30Si", {"Cu": 70.0, "Si": 30.0}),
        MasterAlloy("Cu-20Mn", {"Cu": 80.0, "Mn": 20.0}),
        MasterAlloy("Cu-10Be", {"Cu": 90.0, "Be": 10.0}),
        MasterAlloy("Cu-30Zn", {"Cu": 70.0, "Zn": 30.0}),
        MasterAlloy("Cu-10Al", {"Cu": 90.0, "Al": 10.0}),
        MasterAlloy("Cu-20Al", {"Cu": 80.0, "Al": 20.0}),
        MasterAlloy("Cu-10Fe", {"Cu": 90.0, "Fe": 10.0}),
        MasterAlloy("Cu-30Sn", {"Cu": 70.0, "Sn": 30.0}),
    ],
    "Magnesium": [
        MasterAlloy("Mg-30Al", {"Mg": 70.0, "Al": 30.0}),
        MasterAlloy("Mg-50Al", {"Mg": 50.0, "Al": 50.0}),
        MasterAlloy("Mg-20Zn", {"Mg": 80.0, "Zn": 20.0}),
        MasterAlloy("Mg-10Mn", {"Mg": 90.0, "Mn": 10.0}),
        MasterAlloy("Mg-5Zr", {"Mg": 95.0, "Zr": 5.0}, "Grain refiner"),
        MasterAlloy("Mg-10RE", {"Mg": 90.0, "RE": 10.0}, "Rare-earth"),
    ],
}

BASE_METALS = {
    "Aluminum": {"symbol": "Al", "default_purity": 99.7},
    "Copper": {"symbol": "Cu", "default_purity": 99.9},
    "Magnesium": {"symbol": "Mg", "default_purity": 99.8},
    "Zinc": {"symbol": "Zn", "default_purity": 99.9},
    "Nickel": {"symbol": "Ni", "default_purity": 99.5},
    "Iron": {"symbol": "Fe", "default_purity": 99.5},
}


# ---------------------------------------------------------------------------
# Calculation engine
# ---------------------------------------------------------------------------

def suggest_masters(base: str, target_elements: List[str]) -> List[MasterAlloy]:
    candidates = COMMON_MASTERS.get(base, [])
    base_sym = BASE_METALS[base]["symbol"]
    suggested = []
    for ma in candidates:
        alloying = [el for el in ma.composition if el != base_sym]
        if any(el in target_elements for el in alloying):
            suggested.append(ma)
    seen = set()
    unique = []
    for m in suggested:
        if m.name not in seen:
            seen.add(m.name)
            unique.append(m)
    return unique


def solve_charge(base_symbol, base_purity, target, masters, melt_mass=1000.0):
    elements = set(target.keys()) | {base_symbol}
    for ma in masters:
        elements |= set(ma.composition.keys())
    elements = sorted(elements)

    n_masters = len(masters)
    n_vars = n_masters + 1
    alloying_elements = [e for e in elements if e != base_symbol]
    n_eq = len(alloying_elements)

    if n_eq == 0:
        return {
            "weights": {"Base metal": melt_mass},
            "achieved": {base_symbol: base_purity},
            "success": True,
            "message": "Pure base metal – no master alloys needed.",
        }

    A = np.zeros((n_eq, n_vars))
    b = np.zeros(n_eq)

    for i, el in enumerate(alloying_elements):
        target_pct = target.get(el, 0.0)
        b[i] = target_pct * melt_mass / 100.0
        for j, ma in enumerate(masters):
            A[i, j] = ma.composition.get(el, 0.0) / 100.0
        A[i, n_masters] = 0.0

    try:
        A_aug = np.vstack([A, np.ones(n_vars)])
        b_aug = np.append(b, melt_mass)
        sol, residuals, rank, s = np.linalg.lstsq(A_aug, b_aug, rcond=None)
        sol = np.clip(sol, 0.0, None)
        total = sol.sum()
        if total > 1e-6:
            sol *= melt_mass / total

        weights = {}
        for j, ma in enumerate(masters):
            if sol[j] > 0.05:
                weights[ma.name] = round(sol[j], 2)
        base_w = round(sol[n_masters], 2)
        if base_w > 0.05:
            weights[f"Base metal ({base_symbol}, {base_purity}%)"] = base_w

        achieved = {e: 0.0 for e in elements}
        for j, ma in enumerate(masters):
            w = sol[j]
            for el, pct in ma.composition.items():
                achieved[el] = achieved.get(el, 0.0) + w * pct / 100.0
        achieved[base_symbol] = achieved.get(base_symbol, 0.0) + sol[n_masters] * (base_purity / 100.0)

        total_mass = sum(sol)
        if total_mass > 0:
            achieved = {e: round(100.0 * v / total_mass, 3) for e, v in achieved.items()}

        return {
            "weights": weights,
            "achieved": achieved,
            "success": True,
            "message": "Calculation successful",
        }
    except Exception as e:
        return {"weights": {}, "achieved": {}, "success": False, "message": str(e)}


# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

class AlloyApp:
    def __init__(self):
        self.base_metal = "Aluminum"
        self.purity = 99.7
        self.melt_mass = 1000.0
        self.selected_masters: List[MasterAlloy] = []
        self.custom_masters: List[MasterAlloy] = []
        self.target_rows = []
        self.master_checkboxes = {}
        self.result = None

        # Modern bright theme
        ui.colors(
            primary="#2563eb",      # bright blue
            secondary="#0ea5e9",    # sky
            accent="#10b981",       # emerald
            positive="#22c55e",
            negative="#ef4444",
            warning="#f59e0b",
            info="#3b82f6",
        )

        self.build_ui()

    def build_ui(self):
        # Global background
        ui.query("body").style("""
            background: 
                radial-gradient(circle at 15% 50%, rgba(14, 165, 233, 0.08) 0%, transparent 40%),
                radial-gradient(circle at 85% 30%, rgba(16, 185, 129, 0.07) 0%, transparent 45%),
                linear-gradient(160deg, #0f172a 0%, #1e293b 40%, #0f172a 100%);
                min-height: 100vh;
                color: #e2e8f0;
                """)

        # ========== HEADER ==========
        with ui.header().classes("bg-white shadow-sm border-b border-blue-100"):
            with ui.row().classes("w-full max-w-6xl mx-auto items-center px-4 py-3"):
                with ui.row().classes("items-center gap-3"):
                    ui.icon("science", size="32px").classes("text-blue-600")
                    with ui.column().classes("gap-0"):
                        ui.label("Alloy Composition Control").classes("text-xl font-bold text-slate-800")
                        ui.label("Melting & Casting Charge Calculator").classes("text-xs text-slate-500")
                ui.space()
                ui.badge("1 kg basis", color="blue").props("outline")

        # ========== MAIN CONTENT ==========
        with ui.column().classes("w-full max-w-6xl mx-auto px-4 py-6 gap-6"):

            # ---- STEP 1: Base Metal ----
            with ui.card().classes("w-full shadow-md rounded-2xl border-0 overflow-hidden"):
                with ui.row().classes("bg-gradient-to-r from-blue-600 to-sky-500 text-white px-5 py-3 items-center gap-3"):
                    ui.icon("hardware", size="24px")
                    ui.label("1. Base Metal").classes("text-lg font-semibold")
                with ui.row().classes("p-5 gap-6 items-end flex-wrap"):
                    self.base_select = ui.select(
                        options=list(BASE_METALS.keys()),
                        value=self.base_metal,
                        label="Select Base Metal",
                        on_change=self.on_base_change,
                    ).classes("w-56").props("outlined dense")
                    self.purity_input = ui.number(
                        label="Purity (%)",
                        value=self.purity,
                        min=90.0, max=100.0, step=0.01, format="%.2f",
                    ).classes("w-40").props("outlined dense")
                    ui.button("Apply", on_click=self.apply_purity, icon="check").props("unelevated color=primary")

            # ---- STEP 2: Target Composition ----
            with ui.card().classes("w-full shadow-md rounded-2xl border-0 overflow-hidden"):
                with ui.row().classes("bg-gradient-to-r from-emerald-600 to-teal-500 text-white px-5 py-3 items-center gap-3"):
                    ui.icon("percent", size="24px")
                    ui.label("2. Target Alloy Composition").classes("text-lg font-semibold")
                with ui.column().classes("p-5 gap-3"):
                    ui.label("Enter desired final composition (wt%). Base metal fills the remainder.").classes("text-sm text-slate-600")
                    self.target_container = ui.column().classes("w-full gap-2")
                    self.add_target_row("Cu", 4.5)
                    self.add_target_row("Si", 0.5)
                    self.add_target_row("Mg", 0.5)
                    with ui.row().classes("gap-3 mt-2"):
                        ui.button("+ Add Element", on_click=lambda: self.add_target_row(), icon="add").props("outline color=primary")
                        ui.button("Clear All", on_click=self.clear_targets, icon="delete").props("flat color=negative")

            # ---- STEP 3: Master Alloys ----
            with ui.card().classes("w-full shadow-md rounded-2xl border-0 overflow-hidden"):
                with ui.row().classes("bg-gradient-to-r from-violet-600 to-purple-500 text-white px-5 py-3 items-center gap-3"):
                    ui.icon("inventory_2", size="24px")
                    ui.label("3. Master Alloys").classes("text-lg font-semibold")
                with ui.column().classes("p-5 gap-4"):
                    with ui.row().classes("gap-3 flex-wrap"):
                        ui.button(
                            "Suggest Suitable Masters",
                            on_click=self.suggest_and_show,
                            icon="auto_awesome",
                        ).props("unelevated color=secondary")
                        ui.button(
                            "Add Custom Master",
                            on_click=self.open_custom_dialog,
                            icon="add_circle",
                        ).props("outline color=primary")
                    self.master_container = ui.column().classes("w-full gap-1 max-h-80 overflow-auto")
                    self.refresh_master_list()

            # ---- STEP 4: Calculate ----
            with ui.card().classes("w-full shadow-md rounded-2xl border-0 overflow-hidden"):
                with ui.row().classes("bg-gradient-to-r from-orange-500 to-amber-500 text-white px-5 py-3 items-center gap-3"):
                    ui.icon("calculate", size="24px")
                    ui.label("4. Melt Size & Calculate").classes("text-lg font-semibold")
                with ui.row().classes("p-5 gap-6 items-end flex-wrap"):
                    self.melt_input = ui.number(
                        label="Total Melt Mass (grams)",
                        value=1000.0, min=1.0, step=1.0, format="%.1f",
                    ).classes("w-56").props("outlined dense")
                    ui.button(
                        "Calculate Charge",
                        on_click=self.calculate,
                        icon="play_arrow",
                    ).props("unelevated color=primary size=lg").classes("px-8")

            # ---- RESULTS ----
            self.result_card = ui.card().classes("w-full shadow-lg rounded-2xl border-0 overflow-hidden")
            with self.result_card:
                with ui.row().classes("bg-gradient-to-r from-slate-700 to-slate-800 text-white px-5 py-3 items-center gap-3"):
                    ui.icon("analytics", size="24px")
                    ui.label("Results").classes("text-lg font-semibold")
                self.result_area = ui.column().classes("p-5 w-full")
                with self.result_area:
                    ui.label("Click “Calculate Charge” to see the required weights.").classes("text-slate-500 italic")

            # Footer note
            with ui.card().classes("w-full bg-white/70 shadow-sm rounded-xl border border-slate-100"):
                with ui.column().classes("p-4 gap-1"):
                    ui.label("Notes").classes("font-semibold text-slate-700")
                    ui.markdown(
                        """
- Calculation uses least-squares mass balance (tiny negatives are clipped to zero).
- Recovery / burn-off losses are **not** included — raise target % if you expect losses.
- Residual impurities in high-purity base are treated as negligible.
- Always verify final chemistry by spectrographic analysis after melting.
                        """
                    ).classes("text-sm text-slate-600")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def on_base_change(self, e):
        self.base_metal = e.value
        default_p = BASE_METALS[self.base_metal]["default_purity"]
        self.purity_input.value = default_p
        self.purity = default_p
        self.selected_masters.clear()
        self.refresh_master_list()

    def apply_purity(self):
        self.purity = float(self.purity_input.value or 99.0)
        ui.notify(f"Purity set to {self.purity}%", type="positive", position="top")

    def add_target_row(self, element: str = "", pct: float = 0.0):
        with self.target_container:
            with ui.row().classes("items-center gap-3 bg-slate-50 rounded-lg px-3 py-2") as row:
                el_in = ui.input(label="Element", value=element).classes("w-28").props("outlined dense")
                pct_in = ui.number(label="wt %", value=pct, min=0, max=100, step=0.01, format="%.3f").classes("w-28").props("outlined dense")
                ui.button(icon="delete", on_click=lambda r=row: self.remove_target_row(r)).props("flat dense color=negative round")
                self.target_rows.append((el_in, pct_in, row))

    def remove_target_row(self, row):
        for i, (el, pct, r) in enumerate(self.target_rows):
            if r is row:
                self.target_rows.pop(i)
                break
        row.delete()

    def clear_targets(self):
        for _, _, row in self.target_rows:
            row.delete()
        self.target_rows.clear()

    def get_target_dict(self) -> Dict[str, float]:
        d = {}
        for el_in, pct_in, _ in self.target_rows:
            el = (el_in.value or "").strip()
            if el:
                try:
                    d[el] = float(pct_in.value or 0)
                except (TypeError, ValueError):
                    pass
        return d

    def refresh_master_list(self):
        self.master_container.clear()
        self.master_checkboxes.clear()
        all_masters = COMMON_MASTERS.get(self.base_metal, []) + self.custom_masters
        with self.master_container:
            if not all_masters:
                ui.label("No master alloys available. Add custom ones.").classes("text-slate-500 italic")
                return
            for ma in all_masters:
                with ui.row().classes("items-center gap-3 bg-white hover:bg-blue-50 rounded-lg px-3 py-2 transition-colors border border-slate-100"):
                    cb = ui.checkbox(
                        text="",
                        value=ma in self.selected_masters,
                        on_change=lambda e, m=ma: self.toggle_master(m, e.value),
                    )
                    self.master_checkboxes[ma.name] = cb
                    with ui.column().classes("gap-0 flex-1"):
                        ui.label(ma.name).classes("font-medium text-slate-800")
                        ui.label(", ".join(f"{k}:{v:.0f}%" for k, v in ma.composition.items())).classes("text-xs text-slate-500")
                    if ma.notes:
                        ui.badge(ma.notes, color="blue").props("outline").classes("text-xs")

    def toggle_master(self, ma: MasterAlloy, selected: bool | None):
        selected = bool(selected)
        if selected:
            if ma not in self.selected_masters:
                self.selected_masters.append(ma)
        else:
            if ma in self.selected_masters:
                self.selected_masters.remove(ma)

    def suggest_and_show(self):
        target = self.get_target_dict()
        if not target:
            ui.notify("Please enter at least one alloying element first.", type="warning", position="top")
            return
        suggested = suggest_masters(self.base_metal, list(target.keys()))
        self.selected_masters = suggested[:]
        self.refresh_master_list()
        for ma in suggested:
            if ma.name in self.master_checkboxes:
                self.master_checkboxes[ma.name].value = True
        ui.notify(f"Suggested {len(suggested)} suitable master alloys", type="positive", position="top")

    def open_custom_dialog(self):
        with ui.dialog() as dialog, ui.card().classes("w-96 rounded-2xl"):
            ui.label("Add Custom Master Alloy").classes("text-lg font-bold text-slate-800 mb-2")
            name_in = ui.input(label="Name (e.g. Al-40Cu)").classes("w-full").props("outlined")
            ui.label("Composition (element : wt%)").classes("text-sm text-slate-600 mt-3")
            rows = []
            for _ in range(4):
                with ui.row().classes("gap-2"):
                    e = ui.input(placeholder="Element").classes("w-28").props("outlined dense")
                    p = ui.number(placeholder="%", min=0, max=100).classes("w-24").props("outlined dense")
                    rows.append((e, p))
            notes_in = ui.input(label="Notes (optional)").classes("w-full mt-2").props("outlined")

            def save():
                name = (name_in.value or "").strip()
                if not name:
                    ui.notify("Name is required", type="negative")
                    return
                comp = {}
                for e_in, p_in in rows:
                    el = (e_in.value or "").strip()
                    if el:
                        try:
                            comp[el] = float(p_in.value or 0)
                        except Exception:
                            pass
                if not comp:
                    ui.notify("At least one element needed", type="negative")
                    return
                ma = MasterAlloy(name, comp, notes_in.value or "")
                self.custom_masters.append(ma)
                self.selected_masters.append(ma)
                self.refresh_master_list()
                dialog.close()
                ui.notify(f"Added {name}", type="positive")

            with ui.row().classes("w-full justify-end gap-2 mt-4"):
                ui.button("Cancel", on_click=dialog.close).props("flat")
                ui.button("Save Master", on_click=save, icon="save").props("unelevated color=primary")
        dialog.open()

    def calculate(self):
        self.base_metal = self.base_select.value
        self.purity = float(self.purity_input.value or 99.0)
        self.melt_mass = float(self.melt_input.value or 1000.0)
        target = self.get_target_dict()

        if not target:
            ui.notify("Please define a target composition.", type="warning", position="top")
            return
        if not self.selected_masters:
            ui.notify("Please select at least one master alloy (or use Suggest).", type="warning", position="top")
            return

        base_sym = BASE_METALS[self.base_metal]["symbol"]
        total_target = sum(target.values())
        if total_target > 99.5:
            ui.notify(f"Target elements sum to {total_target:.1f}% — base metal will be almost zero.", type="warning")

        result = solve_charge(base_sym, self.purity, target, self.selected_masters, self.melt_mass)
        self.result = result
        self.show_result(result, target, base_sym)

    def show_result(self, result: dict, target: dict, base_sym: str):
        self.result_area.clear()
        with self.result_area:
            if not result["success"]:
                ui.label(result["message"]).classes("text-red-600 font-medium")
                return

            ui.label(result["message"]).classes("text-emerald-600 font-medium mb-3")

            # Weights
            ui.label(f"Required Charge for {self.melt_mass:.0f} g melt").classes("text-base font-semibold text-slate-800 mb-2")
            columns = [
                {"name": "material", "label": "Material", "field": "material", "align": "left"},
                {"name": "weight", "label": "Weight (g)", "field": "weight", "align": "right"},
                {"name": "pct", "label": "% of Melt", "field": "pct", "align": "right"},
            ]
            rows = []
            total_w = 0.0
            for name, w in result["weights"].items():
                total_w += w
                rows.append({"material": name, "weight": f"{w:.2f}", "pct": f"{100*w/self.melt_mass:.2f}%"})
            rows.append({"material": "TOTAL", "weight": f"{total_w:.2f}", "pct": "100.00%"})
            ui.table(columns=columns, rows=rows, row_key="material").classes("w-full rounded-xl overflow-hidden").props("flat bordered")

            # Verification
            ui.label("Verification – Achieved Composition").classes("text-base font-semibold text-slate-800 mt-6 mb-2")
            ver_cols = [
                {"name": "el", "label": "Element", "field": "el"},
                {"name": "target", "label": "Target %", "field": "target"},
                {"name": "achieved", "label": "Achieved %", "field": "achieved"},
                {"name": "diff", "label": "Δ", "field": "diff"},
            ]
            ver_rows = []
            all_els = set(target.keys()) | set(result["achieved"].keys())
            for el in sorted(all_els):
                t = target.get(el, 0.0)
                a = result["achieved"].get(el, 0.0)
                d = a - t
                ver_rows.append({"el": el, "target": f"{t:.3f}", "achieved": f"{a:.3f}", "diff": f"{d:+.3f}"})
            ui.table(columns=ver_cols, rows=ver_rows, row_key="el").classes("w-full rounded-xl overflow-hidden").props("flat bordered")

            # Scale helper
            with ui.expansion("Scale to another melt size", icon="straighten").classes("w-full mt-4 bg-slate-50 rounded-xl"):
                with ui.row().classes("items-end gap-4 p-2"):
                    scale_in = ui.number(label="New melt mass (g)", value=self.melt_mass, min=1).classes("w-48").props("outlined dense")
                    scale_out = ui.label("").classes("text-sm")
                    def do_scale():
                        factor = float(scale_in.value or self.melt_mass) / self.melt_mass
                        lines = [f"<b>Scaled charge for {scale_in.value:.0f} g:</b><br>"]
                        for name, w in result["weights"].items():
                            lines.append(f"• {name}: <b>{w * factor:.2f} g</b><br>")
                        scale_out.set_text("".join(lines))
                    ui.button("Show Scaled Weights", on_click=do_scale, icon="open_in_new").props("outline color=primary")


def main():
    AlloyApp()
    ui.run(
        title="Alloy Composition Control",
        host="0.0.0.0",
        port=8080,
        reload=False,
        show=True,
        favicon="🔬",
    )


if __name__ in {"__main__", "__mp_main__"}:
    main()