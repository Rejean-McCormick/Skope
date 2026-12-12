import json
import zipfile

import pytest
from skope.encyk_surface import FLAGS, FORMAT, encoded, read_surface, sha


def make_archive(path, duplicate=False):
    atom = {
        'kind': 'DOCUMENTARY_OCCURRENCE',
        'identity': {'mission_id': 'ENR-' + 'a'*32, 'occurrence_sha256': 'b'*64},
        'original': {'source_id': 'test', 'quote': 'source quote', 'start_offset': 0},
        'document_sha256': 'c'*64, 'source': {'sha256': 'c'*64},
    }
    atoms = [atom, atom] if duplicate else [atom]
    counts = dict(documentary=len(atoms), human=0, thematic=0)
    selection = dict(max_items=200, max_bytes=2_000_000, returned=counts,
                     available_in_tested_scope=counts,
                     omitted_by_payload_budget=dict(documentary=0, human=0, thematic=0))
    surface = dict(FLAGS, format=FORMAT, status='partial', concept={'dossier_id': 'test'},
                   source_state_fingerprints={'test': 'd'*64}, selection=selection, atoms=atoms)
    payload = encoded(surface)
    receipt = dict(FLAGS, state='PASS_READ_ONLY_SURFACE', concept='test', selection=selection,
                   payload_sha256=sha(payload), payload_bytes=len(payload))
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('surface.json', payload)
        z.writestr('rapport.json', encoded(receipt))
    return sha(path.read_bytes())


def test_surface_pin_and_scope(tmp_path):
    p = tmp_path/'surface.zip'
    pin = make_archive(p)
    header, groups, receipt = read_surface(p, pin)
    assert header['concept']['dossier_id'] == 'test'
    assert len(groups['documentary']) == 1
    assert receipt['canonical_admission'] is False
    with pytest.raises(ValueError, match='SHA256 mismatch'):
        read_surface(p, '0'*64)


def test_duplicate_rejected(tmp_path):
    p = tmp_path/'surface.zip'
    with pytest.raises(ValueError, match='Duplicate scoped occurrence'):
        read_surface(p, make_archive(p, duplicate=True))
