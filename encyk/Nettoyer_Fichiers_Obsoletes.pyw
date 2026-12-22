# -*- coding: utf-8 -*-
"""Nettoyage local EncyK. Une action destructive ne part jamais au démarrage."""
from pathlib import Path
import importlib.util
import tkinter as tk
from tkinter import ttk,messagebox

ROOT=Path(__file__).resolve().parent
MODULE=ROOT/'00_system/tools/migration/cleanup.py'
MANIFEST=ROOT/'00_system/tools/migration/obsolete-files.json'
spec=importlib.util.spec_from_file_location('encyk_cleanup',MODULE)
cleanup=importlib.util.module_from_spec(spec)
spec.loader.exec_module(cleanup)

class App:
    def __init__(self,window):
        self.window=window;window.title('EncyK — Nettoyage local contrôlé');window.geometry('870x500')
        self.data=[]
        frame=ttk.Frame(window,padding=16);frame.pack(fill='both',expand=True)
        import webbrowser
        wormhole_bar = ttk.Frame(frame)
        wormhole_bar.pack(anchor='w')
        from tkinter import messagebox as wormhole_dialog
        from tkinter import PhotoImage as WormholeImage, TclError as WormholeImageError

        def open_wormhole():
            url = "http://127.0.0.1:47653/"
            try:
                if webbrowser.open_new_tab(url):
                    return
            except (OSError, webbrowser.Error):
                pass
            wormhole_dialog.showerror("Wormhole", f"Aucun navigateur ne s’est ouvert. Ouvrez cette adresse manuellement.\n{url}", parent=wormhole_bar)

        def wormhole_enter(_event):
            wormhole_button.invoke()
            return "break"

        wormhole_button = ttk.Button(
            wormhole_bar, text="Ouvrir Wormhole", takefocus=True, cursor="hand2", command=open_wormhole,
        )
        try:
            # Keep the UCKK symbol available when launched outside the repository.
            wormhole_button.symbol = WormholeImage(master=wormhole_button, data=(
                "iVBORw0KGgoAAAANSUhEUgAAAC4AAAAUCAYAAADyWA/8AAACzElEQVR42s2Vz29UVRTHP+f2DVjeKB0C2G"
                "jKtKhhgfwHEDYQ48YFhEQ3NISZYdoGEkBDAsGEGNKFhQKhM51OgSUrt7pz2YVxJRsSjSLFVI2GTtB5tDPv"
                "fllMUeOP0Jl5JZ7kJu/lvu/7fu55552DJFa7Bo7li9li/mA7mmetVwqFzdli7mK7OkcbIac5UHl7Pv8yCU"
                "XQ4y9JpNrVtQU+X6p+Jfg0DjSTBPTAaGEvcDBlwcSaggN4gnNg+7KjuUPdQL9x4sR6J00LK39TLv+85uDz"
                "5fIPmF1FVnp9ZGRrp+CNRnQe2BY0NNGJ3nUi6l2Kx4G4SfNKJ/rto0d3CN6XWenbavWn5wZ+98aNR8guCt"
                "4bLOYPtKO1CxdcjM0C3sV2udMv5joVbpFNg76WMTWQy21arW7bj/N5ZLsFpXuVysJzB/+yUmkgOwv0u9Tq"
                "Mjc0dqQfbByoB00+7ubndt2I71dmPwHmgOHB0cLbz5wDvmcSyHRT24mAS5JHJ1cuq0Mnj/T9Z4mMFN4S9i"
                "7w2zr1dJXtrsFb7XH2C8Ft4FW/FIz/66A5darX0BSAYLKTvp04OIBvcgaoI45li/n9/zCJHn0IvIZYNEtN"
                "JuGZCPiDavWBwRXAMM1sHRtL/1kiuTeB0wAyJr4vlR7+b8AB6m7dOLAANtgbL3/0tGcbNg2kgF82LPtrSf"
                "mZpKTeRXakkAfNAN6c7ZH3u2iBY9IH96ZnJ5LySizjAPd/XbwJ3AGcPJ+BXV/ZWog3vDSVpFfXGe8/fDhM"
                "h2HYsOU0uAziODD8t8c+l/wZC3oifBzB+ocuiqLvbt163DH40NjRrG/aTjmFYBlJoTMXyvs05vqQQhmhwY"
                "vARiAt/rjvA6ybUQAsAnUgAmqt7mQRRg1Ux4jwqpnZ7xiPBTVJc0HcZBjjHdTyNwxJYLa0IvwrWQ2oGWsc"
                "JgdkgAwCzNDTY7YYX3gCgF2RFDNsRC4AAAAASUVORK5CYII="
            ))
        except WormholeImageError:
            wormhole_button.configure(text="kOA · Ouvrir Wormhole")
        else:
            wormhole_button.configure(image=wormhole_button.symbol, compound="left")
        wormhole_button.bind("<Return>", wormhole_enter)
        wormhole_button.pack(side="left", padx=(0, 10))
        ttk.Label(wormhole_bar,text='Nettoyage après migration',font=('Segoe UI',17,'bold')).pack(side="left")
        ttk.Label(frame,text='Aucun fichier n’est supprimé automatiquement. Seuls les chemins et SHA-256 du manifeste sont acceptés.',wraplength=820).pack(anchor='w',pady=(7,12))
        ttk.Label(frame,text='Racine : '+str(ROOT)).pack(anchor='w')
        ttk.Label(frame,text='Manifeste : '+str(MANIFEST)).pack(anchor='w',pady=(0,8))
        cols=('path','status','reason')
        self.tree=ttk.Treeview(frame,columns=cols,show='headings',selectmode='extended')
        for col,width in [('path',325),('status',155),('reason',300)]:self.tree.heading(col,text=col);self.tree.column(col,width=width)
        self.tree.pack(fill='both',expand=True,pady=8)
        self.info=tk.StringVar()
        ttk.Label(frame,textvariable=self.info,wraplength=820).pack(anchor='w',pady=7)
        buttons=ttk.Frame(frame);buttons.pack(fill='x')
        ttk.Button(buttons,text='Vérifier les fichiers',command=self.refresh).pack(side='left')
        self.rm=ttk.Button(buttons,text='Supprimer les éléments sélectionnés…',command=self.remove)
        self.rm.pack(side='right')
        self.refresh()
    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        try:self.data=cleanup.candidates(ROOT,MANIFEST)
        except Exception as exc:
            self.data=[];messagebox.showerror('Manifeste invalide',str(exc));return
        for i,item in enumerate(self.data):self.tree.insert('','end',iid=str(i),values=(item['path'],item['status'],item['reason']))
        eligible=sum(x['status']=='eligible' for x in self.data)
        self.info.set(('Aucun fichier obsolète à supprimer dans ce snapshot.' if not self.data else f'{eligible} fichier(s) admissible(s). Les autres sont conservés.') + ' Les dépôts externes ne sont pas touchés.')
        self.rm.configure(state='normal' if eligible else 'disabled')
    def remove(self):
        chosen=[self.data[int(i)] for i in self.tree.selection()]
        if not chosen:
            messagebox.showinfo('Sélection requise','Sélectionnez d’abord les fichiers admissibles.');return
        if any(x['status']!='eligible' for x in chosen):
            messagebox.showerror('Refus','Un fichier sélectionné est modifié, absent ou non sûr.');return
        names='\n'.join('• '+x['path'] for x in chosen)
        if not messagebox.askyesno('Confirmation de suppression',f'Supprimer définitivement {len(chosen)} fichier(s) locaux ?\n\n{names}\n\nCette action ne peut pas être annulée.'):
            return
        prompt=tk.Toplevel(self.window);prompt.title('Confirmation explicite');prompt.transient(self.window);prompt.grab_set();prompt.resizable(False,False)
        ttk.Label(prompt,text='Tapez SUPPRIMER pour confirmer :',padding=10).pack()
        value=ttk.Entry(prompt,width=30);value.pack(padx=16,pady=8);value.focus_set()
        def confirm():
            if value.get()!='SUPPRIMER':messagebox.showerror('Confirmation','Texte incorrect.',parent=prompt);return
            prompt.destroy()
            try:
                removed=cleanup.delete_selected(ROOT,MANIFEST,[x['path'] for x in chosen]);messagebox.showinfo('Terminé',f'{len(removed)} fichier(s) supprimé(s).')
            except Exception as exc:messagebox.showerror('Suppression annulée',str(exc))
            self.refresh()
        ttk.Button(prompt,text='Confirmer',command=confirm).pack(pady=12)

def main():
    root=tk.Tk();App(root);root.mainloop()
if __name__=='__main__':main()
