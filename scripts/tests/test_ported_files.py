"""Mutation tests for the ported-file hash checker, the required-jobs coupling checker and the
citation checker."""

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(os.environ.get("PORTED_FILES_REPO", Path(__file__).resolve().parents[2])).resolve()
PORTED_CHECK = REPO / "scripts" / "check-ported-files.py"
JOBS_CHECK = REPO / "scripts" / "check-required-jobs.py"
MANIFEST = ".github/scripts/ported-from-keeplin.sha256"
SKIP_LIST = ".github/scripts/tests-requiring-the-evaluator-workflow.txt"
UPSTREAM_COMMIT = "be18dd451835f045acb41948926d14d32078db88"
# sha256 of an empty file, used as a hash that is well-formed but wrong.
WRONG = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def run(check, root):
    return subprocess.run([str(check), str(root)], capture_output=True, text=True, cwd=REPO)


class PortedFileHashes(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        for relative in self.entries():
            source = REPO / relative
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
        manifest = self.root / MANIFEST
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text((REPO / MANIFEST).read_text(encoding="utf-8"), encoding="utf-8")

    def entries(self):
        paths = []
        for line in (REPO / MANIFEST).read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                paths.append(stripped.split("  ", 1)[1])
        return paths

    def test_the_real_repository_passes(self):
        result = run(PORTED_CHECK, REPO)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_intact_fixtures_pass(self):
        self.assertEqual(run(PORTED_CHECK, self.root).returncode, 0)

    def test_a_single_appended_byte_is_detected(self):
        target = self.root / self.entries()[0]
        target.write_bytes(target.read_bytes() + b"\n")
        result = run(PORTED_CHECK, self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("no longer matches", result.stdout)

    def test_every_listed_file_is_checked_independently(self):
        for relative in self.entries():
            with self.subTest(path=relative):
                self.setUp()
                (self.root / relative).write_bytes(b"replaced\n")
                result = run(PORTED_CHECK, self.root)
                self.assertEqual(result.returncode, 1)
                self.assertIn(relative, result.stdout)

    def test_a_missing_ported_file_fails_closed(self):
        (self.root / self.entries()[0]).unlink()
        result = run(PORTED_CHECK, self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing", result.stdout)

    def test_a_missing_manifest_fails_closed(self):
        (self.root / MANIFEST).unlink()
        self.assertEqual(run(PORTED_CHECK, self.root).returncode, 1)

    def test_an_empty_manifest_proves_nothing_and_fails(self):
        (self.root / MANIFEST).write_text("# only comments\n", encoding="utf-8")
        result = run(PORTED_CHECK, self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("proves nothing", result.stdout)

    def test_a_malformed_manifest_line_fails_closed(self):
        (self.root / MANIFEST).write_text("not-a-hash-line\n", encoding="utf-8")
        self.assertEqual(run(PORTED_CHECK, self.root).returncode, 1)

    def test_a_wrong_but_wellformed_hash_is_rejected(self):
        relative = self.entries()[0]
        (self.root / MANIFEST).write_text(f"{WRONG}  {relative}\n", encoding="utf-8")
        self.assertEqual(run(PORTED_CHECK, self.root).returncode, 1)

    def test_the_manifest_pins_the_commit_the_documents_cite(self):
        manifest = (REPO / MANIFEST).read_text(encoding="utf-8")
        self.assertIn(UPSTREAM_COMMIT, manifest)
        documents = (
            "docs/adr/0002-adopt-the-keeplin-review-loop.md",
            ".github/scripts/README.md",
            "CHANGELOG.md",
        )
        for document in documents:
            with self.subTest(document=document):
                self.assertIn(UPSTREAM_COMMIT[:7], (REPO / document).read_text(encoding="utf-8"))

    def skipped_names(self):
        return [
            line
            for line in (REPO / SKIP_LIST).read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]

    def runtime_test_names(self):
        """The evaluator's real test names, taken from `node --test` TAP output.

        An earlier version parsed `test("…")` declarations out of the JavaScript with a regex,
        turning each template literal into a `.*` wildcard. The round-3 review showed that is not
        identity: `test(`x ${refusal.state} y`)` matches "x anything y", so changing the array
        the loop iterates left every listed name still matching. A regex over JavaScript cannot
        see what the runtime produces; the runtime can.

        This needs only `node --test` and its TAP `# tests` line, which is Node 18+. The 22
        pinned in CI is for `--test-skip-pattern`, used by the evaluator step rather than here;
        an earlier version of this docstring attributed that requirement to this test, which was
        the same prose-above-mechanism defect the surrounding work exists to correct.

        Node's absence is a failure rather than a skip: a guard that silently stops running is
        the defect this file exists to prevent.
        """
        suite = REPO / ".github/scripts/check-review-loop.test.js"
        try:
            completed = subprocess.run(
                ["node", "--test", str(suite)], capture_output=True, text=True, cwd=REPO
            )
        except (OSError, ValueError) as error:  # pragma: no cover - environment failure
            self.fail(f"node is required to derive the evaluator's test names: {error}")
        names = re.findall(r"^(?:not )?ok \d+ - (.*?)(?: # (?:SKIP|TODO).*)?$",
                           completed.stdout, re.MULTILINE)
        self.assertTrue(names, f"no TAP results parsed from node --test:\n{completed.stderr[:400]}")
        return names

    def test_every_skipped_name_matches_exactly_one_real_test(self):
        """Identity, not cardinality, and against the runtime rather than the source text.

        The CI step asserts `total - ran == len(list)`, which a pathological list could satisfy
        by having one name match zero tests and another match two. This closes that: each listed
        name must equal exactly one name the runner actually produced, so a rename — including one
        inside the template literal, which the previous regex could not see — fails here.
        """
        names = self.runtime_test_names()
        self.assertEqual(
            len(names), 139, "the pinned suite changed size; re-port and update this expectation"
        )
        for name in self.skipped_names():
            with self.subTest(name=name):
                self.assertEqual(names.count(name), 1, f"{name!r} occurs {names.count(name)} times")

    def test_the_skip_list_is_non_empty_and_free_of_duplicates(self):
        """An empty or duplicated list would make the CI arithmetic assertion vacuous."""
        listed = self.skipped_names()
        self.assertTrue(listed, "the skip list is empty; the CI step would skip nothing")
        self.assertEqual(len(listed), len(set(listed)))

    def test_the_skip_list_declares_itself_a_coverage_reduction(self):
        """The next reader must not mistake this for a convenience."""
        text = (REPO / SKIP_LIST).read_text(encoding="utf-8")
        self.assertIn("COVERAGE REDUCTION", text)
        self.assertIn("stage 3", text)

    def test_the_skip_list_names_the_absent_workflow_as_its_reason(self):
        text = (REPO / SKIP_LIST).read_text(encoding="utf-8")
        self.assertIn("review-loop-evaluator.yml", text)
        self.assertNotIn(
            "review-loop-evaluator.yml",
            "\n".join(p.name for p in (REPO / ".github/workflows").iterdir()),
            "the workflow is present, so these tests should not be skipped",
        )

    def test_the_manifest_covers_every_file_claimed_verbatim(self):
        """A file may not be described as a verbatim copy without being hash-pinned."""
        listed = set(self.entries())
        self.assertEqual(
            listed,
            {
                ".github/scripts/check-review-loop.js",
                ".github/scripts/check-review-loop.test.js",
                ".github/scripts/check-review-loop-recovery.js",
            },
        )


class RequiredJobsCoupling(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        for relative in (".github/scripts/check-review-loop.js", ".github/workflows/ci.yml"):
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((REPO / relative).read_bytes())

    def workflow(self):
        return self.root / ".github/workflows/ci.yml"

    def test_the_real_repository_passes(self):
        result = run(JOBS_CHECK, REPO)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_intact_fixtures_pass(self):
        self.assertEqual(run(JOBS_CHECK, self.root).returncode, 0)

    def test_renaming_a_required_ci_job_is_detected(self):
        text = self.workflow().read_text(encoding="utf-8")
        self.workflow().write_text(
            text.replace("name: Knowledge graph up to date", "name: Graph"), encoding="utf-8"
        )
        result = run(JOBS_CHECK, self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Knowledge graph up to date", result.stdout)

    def test_renaming_the_other_required_ci_job_is_detected(self):
        text = self.workflow().read_text(encoding="utf-8")
        self.workflow().write_text(
            text.replace("name: Check, Test & Lint", "name: Checks"), encoding="utf-8"
        )
        self.assertEqual(run(JOBS_CHECK, self.root).returncode, 1)

    def test_a_workflow_with_no_job_names_fails_closed(self):
        self.workflow().write_text("name: CI\non: push\n", encoding="utf-8")
        result = run(JOBS_CHECK, self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("cannot determine the coupling", result.stdout)

    def test_an_evaluator_without_the_literal_fails_closed(self):
        target = self.root / ".github/scripts/check-review-loop.js"
        target.write_text("module.exports = {};\n", encoding="utf-8")
        result = run(JOBS_CHECK, self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("cannot determine the coupling", result.stdout)

    def test_a_missing_file_fails_closed(self):
        (self.root / ".github/workflows/ci.yml").unlink()
        self.assertEqual(run(JOBS_CHECK, self.root).returncode, 1)

    def test_step_names_do_not_count_as_job_names(self):
        """Step `name:` sits deeper than job `name:`; matching it would mask a real rename."""
        text = self.workflow().read_text(encoding="utf-8")
        self.assertIn("      - name: Type-check", text)
        self.workflow().write_text(
            text.replace("    name: Check, Test & Lint", "    name: Renamed")
            .replace("      - name: Type-check", "      - name: Check, Test & Lint"),
            encoding="utf-8",
        )
        self.assertEqual(run(JOBS_CHECK, self.root).returncode, 1)


if __name__ == "__main__":
    unittest.main()


class DocIdentifierResolution(unittest.TestCase):
    """The check that closes the class of defect four review rounds kept finding."""

    CHECK = REPO / "scripts" / "check-doc-identifiers.py"

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        (self.root / "scripts" / "tests").mkdir(parents=True)
        (self.root / "scripts" / "tests" / "test_example.py").write_text(
            "def test_a_real_one(self):\n    pass\n", encoding="utf-8"
        )
        (self.root / "doc.md").write_text("Pinned by `test_a_real_one`.\n", encoding="utf-8")

    def test_the_real_repository_passes(self):
        result = run(self.CHECK, REPO)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_intact_fixtures_pass(self):
        self.assertEqual(run(self.CHECK, self.root).returncode, 0)

    def test_a_citation_of_a_nonexistent_test_fails(self):
        (self.root / "doc.md").write_text("Pinned by `test_a_renamed_one`.\n", encoding="utf-8")
        result = run(self.CHECK, self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("test_a_renamed_one", result.stdout)
        self.assertIn("doc.md:1", result.stdout)

    def test_yaml_comments_are_a_scanned_surface(self):
        """F-101 lived in a ci.yml comment, which no other check can reach."""
        workflow = self.root / ".github" / "workflows"
        workflow.mkdir(parents=True)
        (workflow / "ci.yml").write_text("# see test_a_ghost\n", encoding="utf-8")
        result = run(self.CHECK, self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn(".github/workflows/ci.yml:1", result.stdout)

    def test_txt_surfaces_are_scanned(self):
        """The skip-list header is a .txt file and has been wrong three times."""
        scripts = self.root / ".github" / "scripts"
        scripts.mkdir(parents=True)
        (scripts / "list.txt").write_text("# guarded by test_a_ghost\n", encoding="utf-8")
        self.assertEqual(run(self.CHECK, self.root).returncode, 1)

    def test_a_filename_is_not_a_citation(self):
        (self.root / "doc.md").write_text("See `test_ported_files.py`.\n", encoding="utf-8")
        self.assertEqual(run(self.CHECK, self.root).returncode, 0)

    def test_no_definitions_refuses_rather_than_passing_vacuously(self):
        (self.root / "scripts" / "tests" / "test_example.py").unlink()
        result = run(self.CHECK, self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("vacuously", result.stdout)

    def test_the_checker_does_not_claim_to_verify_what_a_cited_test_asserts(self):
        """The one claim it must not make is the one that would repeat the defect."""
        source = self.CHECK.read_text(encoding="utf-8")
        self.assertIn("does not and cannot prove", source)

    def test_no_opt_out_marker_is_honoured(self):
        """"No escape hatch" was a decision, and until now it was protected only by prose.

        An opt-out would be reachable by exactly the sentences most likely to be wrong: a
        citation someone could not make resolve. Removing it later should be a deliberate act
        that fails this test, not a quiet addition nobody notices.
        """
        source = self.CHECK.read_text(encoding="utf-8")
        for marker in ("noqa", "doc-identifiers-ignore", "check-14-ignore", "# skip-citation"):
            with self.subTest(marker=marker):
                self.assertNotIn(marker, source)

    def test_a_document_cannot_opt_out_of_the_citation_check(self):
        """The behavioural half: a plausible opt-out comment must not rescue a bad citation."""
        (self.root / "doc.md").write_text(
            "<!-- doc-identifiers-ignore -->\nPinned by `test_a_renamed_one`.\n", encoding="utf-8"
        )
        self.assertEqual(run(self.CHECK, self.root).returncode, 1)
