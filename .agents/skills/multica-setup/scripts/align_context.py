#!/usr/bin/env python3
"""Offline, evidence-backed context completion. Caller authenticates before run.

Python 3.9+, stdlib only. Never execute product commands or contact Multica.
"""

import argparse
import json
from pathlib import Path
import stat
import sys


SOURCE_ROOT = next(
    parent for parent in Path(__file__).resolve().parents
    if (parent / 'multica-setup.py').is_file()
    and (parent / 'scripts/multica-sync/project_setup.py').is_file()
)
sys.path.insert(0, str(SOURCE_ROOT / 'scripts/multica-sync'))
import project_setup as context  # noqa: E402


class AlignmentError(ValueError):
    """Fixed diagnostics only: never echo candidate values or credential input."""


def prepare(payload):
    if not isinstance(payload, dict) or set(payload) != {'repos'}:
        raise AlignmentError('Expected a repos array.')
    repos = payload['repos']
    if not isinstance(repos, list) or not repos:
        raise AlignmentError('Expected at least one repository.')
    plans, seen = [], set()
    for index, item in enumerate(repos, 1):
        if (not isinstance(item, dict)
                or set(item) - {'path', 'language', 'values', 'evidence'}
                or not {'path', 'values', 'evidence'} <= set(item)):
            raise AlignmentError('Invalid repository record.')
        language = item.get('language', 'zh_CN')
        if language not in ('zh_CN', 'en_US'):
            raise AlignmentError('Invalid context language.')
        if not isinstance(item['path'], str) or not Path(item['path']).is_absolute():
            raise AlignmentError('Repository paths must be absolute.')
        root = context.checked_repo(item['path'])
        if root == SOURCE_ROOT or root in seen:
            raise AlignmentError('Template repository or duplicate target rejected.')
        seen.add(root)
        values, evidence = item['values'], item['evidence']
        if (not isinstance(values, dict) or not isinstance(evidence, dict)
                or set(values) != set(evidence)
                or set(values) - set(context.CONTEXT_FIELDS)):
            raise AlignmentError('Values need matching evidence and known field names.')
        plan = context.plan_completion(root, language)
        for key, raw in values.items():
            if (not isinstance(raw, str) or not isinstance(evidence[key], str)
                    or not evidence[key].strip()):
                raise AlignmentError('Each concrete answer needs nonempty evidence.')
            value = context.validate_context_value(root, key, raw)
            if key not in plan['missing']:
                if plan['values'].get(key) == value:
                    continue
                raise AlignmentError('An answer conflicts with an existing declaration or detected fact.')
            if not context.replaceable_context(plan, key):
                raise AlignmentError('A concrete declaration cannot be replaced.')
            plan['values'][key] = value
            plan['missing'].remove(key)
        context.recommended_completion(plan)
        plan['deferred'] = list(plan['missing'])
        # Validate the complete rendered document, not just supplied answers.
        rendered = context.render_completion(plan)
        status = context.inspect_context(root, rendered.decode('utf-8-sig'))
        plan['alignment'] = {
            'index': index,
            'changed': rendered != plan['original'],
            'context_status': status['status'],
            'required_pending': [key for key in plan['missing'] if key in context.REQUIRED_CONTEXT],
            'supplied_fields': sorted(values),
            'written': False,
        }
        plans.append(plan)
    return plans


def apply(plans, mode, results):
    # Prevalidate all repositories; individual publications remain atomic.
    for plan in plans:
        context.validate_completion_revision(plan)
    for plan in plans:
        if mode == 'run':
            changed = context.write_completion(plan)
            plan['alignment']['written'] = changed
        results.append(dict(plan['alignment']))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--answers-file', required=True, type=Path)
    parser.add_argument('--mode', choices=('dry-run', 'run'), default='dry-run')
    args = parser.parse_args(argv)
    report = {'mode': args.mode, 'repos': [], 'execution_ready': False}
    try:
        source = args.answers_file
        info = source.lstat()
        if (not stat.S_ISREG(info.st_mode)
                or getattr(info, 'st_file_attributes', 0) & 0x400
                or info.st_size > 2 * 1024 * 1024):
            raise AlignmentError('Answers must be a regular JSON file under 2 MiB.')
        payload = json.loads(source.read_text(encoding='utf-8-sig'))
        apply(prepare(payload), args.mode, report['repos'])
    except AlignmentError as error:
        report['error'] = str(error)
    except (context.SetupError, OSError, ValueError, UnicodeError):
        report['error'] = 'Context validation, revision or file access failed; existing declarations were preserved.'
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if 'error' in report else 0


if __name__ == '__main__':
    raise SystemExit(main())
