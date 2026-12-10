import sys
from pathlib import Path
import tkinter as tk
import pytest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import App, auto_scale

def test_auto_scale():
    assert auto_scale(300,200)==.75
    assert auto_scale(1100,760)==1.
    assert auto_scale(5000,4000)==2.

def test_display_preserves_analysis(monkeypatch,tmp_path):
    try:app=App()
    except tk.TclError:pytest.skip('Graphical display unavailable')
    try:
        app.update();app.geometry('650x450');app.update()
        app.display_size.set('75%');app.apply_scale();app.update()
        assert app.scale==.75
        assert app.viewport.xview()[1]<1
        assert app.viewport.yview()[1]<1
        app.raw=np.linspace(1.,10.,80)
        app.loaded_path=Path('example.txt');app.refresh_params()
        monkeypatch.setattr('app.messagebox.showerror',lambda *a,**k:pytest.fail(str(a)))
        app.run_analysis();app.update()
        assert len(app.results)==80
        result=app.results
        values=(app.p1.get(),app.p2.get(),app.min_size.get())
        app.display_size.set('200%');app.apply_scale();app.update()
        assert app.scale==2.
        assert app.results is result
        assert (app.p1.get(),app.p2.get(),app.min_size.get())==values
        assert app.viewport.xview()[1]<1
        assert app.viewport.yview()[1]<1
        app.fit_display();app.update()
        assert app.display_size.get()=='Auto'
        assert app.scale==.75
        output=tmp_path/'result.csv'
        monkeypatch.setattr('app.filedialog.asksaveasfilename',lambda **kw:str(output))
        app.export_csv()
        assert len(output.read_text(encoding='utf-8-sig').splitlines())==81
    finally:app.destroy()
