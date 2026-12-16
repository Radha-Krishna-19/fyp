"""
build_crystal3d_data.py - the result-file numbers behind the 3D page "From a CIF to a crystal"
(website/crystal3d.html).

The 3D page runs steps 1-9 (atoms, bonds, building blocks, face families, the cut and the water caps)
in the browser from the CIF itself, with the site's own JavaScript (mof_decompose.js, mof_cif_shape.js),
so it works for any CIF a reader loads. Three things cannot be computed in a browser and are read here
from committed result files:

  energies   surface energy of each face family under CHGNet 0.3.0, MACE-MP-0 and uMOF-MH, for the
             laboratory MOFs offered as presets, from the team's Kaggle run
             data/second_model_check/g070_rescoring_results_extra_2026-12-16.zip (partB/<MOF>.json)
  zif8       the terms of the surface-energy formula for the ZIF-8 {110} slab, and the pipeline's own
             count of broken bonds and water molecules per repeat, from website/pipeline_code_data.js
             (written by build_page_data.py from the pipeline run)
  water      the energy of one water molecule under each model and the liquid-water shift, from the
             same Kaggle run (run_info.json)

The 200 crystal shapes of the last step are read by the page from website/screen_shapes.js.
The four preset CIFs are the ones already in website/ (ZIF-8.cif, HKUST-1.cif, MOF5.cif, UiO-66.cif); their text is
written into the data file (cif_text), so the page loads them with no network request.

Output: website/crystal3d_data.js            Runs on Python 3.11 with the standard library only.
Usage:  python code/morphology/pipeline_walkthrough/build_crystal3d_data.py
"""
import json, os, shutil, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
WEB = os.path.join(REPO, 'website')
ZIP = os.path.join(REPO, 'data', 'second_model_check', 'g070_rescoring_results_extra_2026-12-16.zip')
MODELS = ['CHGNet 0.3.0', 'MACE-MP-0', 'uMOF-MH']

# preset name on the page -> (CIF file inside website/, name in the Kaggle run and in the laboratory table)
PRESETS = {'ZIF-8': ('ZIF-8.cif', 'ZIF-8'), 'HKUST-1': ('HKUST-1.cif', 'HKUST-1'),
           'MOF-5': ('MOF5.cif', 'IRMOF-1'), 'UiO-66': ('UiO-66.cif', 'UiO-66')}


def main():
    z = zipfile.ZipFile(ZIP)
    root = 'g070_rescoring_results_extra/'
    run = json.loads(z.read(root + 'run_info.json'))
    lab = json.load(open(os.path.join(REPO, 'code/morphology/rescoring/results/rescoring_extra_summary.json'),
                         encoding='utf-8'))['laboratory']
    presets = {}
    for name, (cif, key) in PRESETS.items():
        d = json.loads(z.read(root + f'partB/{key}.json'))
        energies = {m: {k: round(v, 4) for k, v in d[m]['gamma'].items()} for m in MODELS}
        cheapest = {m: min(energies[m], key=energies[m].get) for m in MODELS}
        assert all(len(e) >= 3 for e in energies.values()), name
        L = lab[key]      # laboratory shape, its main face and how well it is documented (summarise_rescoring.py)
        presets[name] = dict(cif=cif, run_name=key, energies=energies, cheapest=cheapest, lab_shape=L['lab_shape'],
                             lab_face=L['lab_face'], lab_evidence=L['evidence'],
                             source=f'data/second_model_check/g070_rescoring_results_extra_2026-12-16.zip, partB/{key}.json')
    # ZIF-8: the slab of the pipeline itself
    s = open(os.path.join(WEB, 'pipeline_code_data.js'), encoding='utf-8').read()
    P = json.loads(s[s.index('{'):s.rindex('}') + 1])
    T, slab = P['T'], P['F']['slab']
    added = {e: slab['healed_sym'].count(e) - slab['sym'].count(e) for e in ('O', 'H')}
    assert added == {'O': slab['n_water'], 'H': 2 * slab['n_water']}, added          # n water = n O added, 2n H added
    zif8 = dict(E_slab=T['E_slab'], N=T['N'], e_bulk=T['e_bulk'], n_w=T['n_w'], E_w=T['E_w'], A=T['A'],
                dmu_liq=T['dmu_liq'], gamma_liq=T['g_liq'], thickness=slab['thickness'], area=slab['area'],
                n_water=slab['n_water'], broken_bonds=slab['broken_tot']['ML'], broken_per_face=slab['broken_tot']['ML'] // 2,
                atoms_per_repeat=slab['n_atoms'],
                source='website/pipeline_code_data.js (T and F.slab, written by build_page_data.py from the pipeline run)')
    # the formula must give the stored surface energy (J/m2 from eV/A2)
    g = (T['E_slab'] - T['N'] * T['e_bulk'] - T['n_w'] * (T['E_w'] + T['dmu_liq'])) / (2 * T['A']) * 16.021766
    assert abs(g - T['g_liq']['110']) < 2e-4, (g, T['g_liq'])
    # the same {110} slab with the water counted as a lone molecule (delta mu = 0): the pipeline page's g_free
    g0 = (T['E_slab'] - T['N'] * T['e_bulk'] - T['n_w'] * T['E_w']) / (2 * T['A']) * 16.021766
    assert abs(g0 - T['g_free']['110']) < 2e-4, (g0, T['g_free'])
    zif8.update(gamma_free=T['g_free'], open_frac_co2=T['open_frac'])
    zif8['gamma_check'] = round(g, 4)
    # the preset CIFs travel inside the data file, so the page needs no network request (and works opened as a file)
    for name, P_ in presets.items():
        P_['cif_text'] = open(os.path.join(WEB, P_['cif']), encoding='utf-8').read()
    out = dict(source='code/morphology/pipeline_walkthrough/build_crystal3d_data.py', presets=presets, zif8=zif8,
               water_eV=run['water_energies_eV'], dmu_eV=run['dmu_eV'], models=MODELS)
    with open(os.path.join(WEB, 'crystal3d_data.js'), 'w', encoding='utf-8') as f:
        f.write('/* written by code/morphology/pipeline_walkthrough/build_crystal3d_data.py; do not edit by hand */\n')
        f.write('window.CRYSTAL3D_DATA = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print('website/crystal3d_data.js:', ', '.join(presets), '| ZIF-8 gamma check', zif8['gamma_check'])


if __name__ == '__main__':
    main()
