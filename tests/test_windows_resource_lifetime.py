"""Platform-independent checks for resource and terminal-state contracts."""
import json
import sqlite3
import threading
from contextlib import closing
from unittest.mock import patch

import pytest
from skope import extraction, massive


def test_extraction_does_not_expose_terminal_status_while_worker_active(tmp_path):
    folder = tmp_path / ('a' * 32)
    folder.mkdir()
    extraction._atomic(folder / 'state.json', {'state': 'completed', 'evidence_path': str(folder)})
    with patch.dict(extraction._RUNNING, {folder.name: threading.Event()}):
        state = extraction._state(folder)
        assert state['state'] == 'finalizing'
        assert not state['evidence_ready']
    assert extraction._state(folder)['evidence_ready']


def test_inventory_status_closes_database_and_waits_for_worker(tmp_path):
    folder = tmp_path / ('b' * 32)
    folder.mkdir()
    path = folder / 'state.sqlite'
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('CREATE TABLE status(state,selected,expanded,pending,created_at,updated_at,message)')
        db.execute("INSERT INTO status VALUES('completed',1,1,0,0,0,'Done')")
    (folder / 'recipe.json').write_text(json.dumps({'max_entities': 0, 'root': 'Q1', 'default_depth': 1, 'geography': {'mode': 'annotate'}}), encoding='utf-8')
    (folder / 'selected-qids.jsonl').write_text('{"wikidata_qid":"Q1"}\n', encoding='utf-8')
    db = sqlite3.connect(path)
    with patch.object(massive.sqlite3, 'connect', return_value=db), patch.dict(massive._running, {folder.name: threading.Event()}):
        status = massive._status(folder)
        assert status['state'] == 'running'
        assert not status['output_ready']
    with pytest.raises(sqlite3.ProgrammingError, match='closed'):
        db.execute('SELECT 1')
    assert massive._status(folder)['output_ready']
