#!/usr/bin/env python3
"""Regression tests for the configuration driven image set."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import versions  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


class ConfigTest(unittest.TestCase):
    def setUp(self):
        self.config = versions.load()

    def test_config_is_valid(self):
        self.assertEqual(self.config['schema'], 1)

    def test_ids_are_unique(self):
        ids = versions.image_ids(self.config)
        self.assertEqual(len(ids), len(set(ids)))

    def test_plan_respects_parents(self):
        seen = set()
        for entry in versions.plan(self.config):
            parent = entry.get('parent')
            if parent:
                self.assertIn(parent, seen, f'{entry["id"]} built before {parent}')
            seen.add(entry['id'])

    def test_every_entry_has_a_context(self):
        for entry in versions.entries(self.config):
            self.assertTrue((ROOT / entry['context'] / 'Dockerfile').is_file(), entry['id'])

    def test_variant_inherits_its_context(self):
        variant = versions.image_entry('edge-dev-ubuntu-cuda-126', self.config)
        base = versions.image_entry('edge-dev-ubuntu-cuda', self.config)
        self.assertEqual(variant['context'], base['context'])
        self.assertNotEqual(variant['build_args']['TORCH_VERSION'],
                            base['build_args']['TORCH_VERSION'])

    def test_verify_commands_are_rendered(self):
        for entry in versions.entries(self.config):
            for command in entry.get('verify', []):
                rendered = versions.render(command, entry.get('versions', {}))
                self.assertNotIn('{{', rendered)
                self.assertNotIn('{{', versions.render(entry['title'], entry.get('versions', {})))

    def test_plan_renders_placeholders(self):
        for entry in versions.plan(self.config):
            for command in entry.get('verify', []):
                self.assertNotIn('{{', command, entry['id'])
            self.assertNotIn('{{', entry['title'])

    def test_matrix_covers_every_image(self):
        matrix_ids = [item['id'] for item in versions.matrix(self.config)['include']]
        self.assertEqual(matrix_ids, versions.image_ids(self.config))

    def test_lock_matches_configured_images(self):
        lock = versions.load_lock()
        if not lock:
            self.skipTest('no release lock yet')
        for image in lock['images']:
            self.assertIn(image, versions.image_ids(self.config),
                          'locked image is not part of the configuration')
        self.assertTrue(lock['tag'].startswith('sha-'))

    def test_readme_is_regenerated(self):
        readme = (ROOT / 'README.md').read_text()
        for entry in versions.entries(self.config):
            self.assertIn(entry['id'], readme, 'README does not mention the image')
        self.assertIn('<!-- images:start -->', readme)
        self.assertIn('<!-- digests:start -->', readme)

    def test_placeholders_resolve(self):
        with self.assertRaises(versions.ConfigError):
            versions.render('{{missing}}', {'python': '3.12'})

    def test_derivative_images_drop_test_fixtures(self):
        for entry in versions.entries(self.config):
            if entry.get('kind') != 'derivative':
                continue
            dockerfile = (ROOT / entry['context'] / 'Dockerfile').read_text()
            self.assertIn('tornado/test', dockerfile, entry['id'])

    def test_dockerfiles_accept_the_configured_versions(self):
        cuda = (ROOT / 'dev-cuda' / 'Dockerfile').read_text()
        self.assertIn('ARG TORCH_VERSION', cuda)
        self.assertIn('ARG CUDA_HOME_PATH', cuda)
        python = (ROOT / 'dev-python' / 'Dockerfile').read_text()
        self.assertIn('ARG NUMPY_VERSION', python)


if __name__ == '__main__':
    unittest.main(verbosity=2)
