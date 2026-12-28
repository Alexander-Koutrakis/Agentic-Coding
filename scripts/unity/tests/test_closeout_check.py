import pytest

import closeout_check
from conftest import CLEAN_CS, PROJECT, run_gate

ASSETS = f"{PROJECT}/Assets"
TEST_ASMDEF = '{\n    "name": "Kit.Tests",\n    "defineConstraints": [\n        "UNITY_INCLUDE_TESTS"\n    ]\n}\n'
HOOK = '[assembly: System.Runtime.CompilerServices.InternalsVisibleTo("Kit.Tests")]\n'


def card(feature="vines", allow=(f"{ASSETS}/Kit/**",)):
    lines = "\n".join(f"  - {g}" for g in allow)
    return (f"# Task 001\n\nBranch: `feature/{feature}` · Plan: `docs/features/{feature}/implementation-plan.md`\n\n"
            f"## Scope\n```scope\nallow:\n{lines}\ntests: may-change\n```\n")


def check(repo, *extra):
    return run_gate(closeout_check, repo, *extra)


@pytest.fixture
def vines(repo):
    """feature/vines with the feature itself, and everything a closeout has to remove."""
    repo.git("switch", "-q", "-c", "feature/vines")
    repo.asset("Kit/Vine.cs", CLEAN_CS)
    repo.write(f"{ASSETS}/Kit/README.md", "Vines.\n")
    repo.meta(f"{ASSETS}/Kit/README.md")
    repo.asset("Kit/Tests/EditMode/VineTests.cs", CLEAN_CS)
    repo.asset("Kit/Tests/EditMode/Kit.Tests.asmdef", TEST_ASMDEF)
    repo.asset("Kit/AssemblyInfo.cs", HOOK)
    repo.asset("Profiling/VineSweep.cs", CLEAN_CS)
    repo.asset("Scenes/VinePerf.unity", "scene\n")
    repo.write("docs/features/vines/feature.md", "# Feature\n")
    repo.write("docs/tasks/001-vine.md", card())
    repo.commit("vines")
    return repo


def remove_leftovers(repo):
    repo.git("rm", "-rq", f"{ASSETS}/Kit/Tests", f"{ASSETS}/Kit/Tests.meta", f"{ASSETS}/Kit/AssemblyInfo.cs",
             f"{ASSETS}/Kit/AssemblyInfo.cs.meta", f"{ASSETS}/Profiling", f"{ASSETS}/Profiling.meta",
             f"{ASSETS}/Scenes", f"{ASSETS}/Scenes.meta", "docs/features/vines", "docs/tasks/001-vine.md")


def test_check_fails_and_names_every_kind_of_leftover(vines):
    code, out = check(vines)

    assert code == 1
    assert out.startswith("FAIL closeout: 2 tests, 2 harness, 1 hooks, 2 docs (feature vines, 0 kept)")
    for expected in (f"tests: {ASSETS}/Kit/Tests/EditMode/VineTests.cs", f"tests: {ASSETS}/Kit/Tests/EditMode/Kit.Tests.asmdef",
                     f"harness: {ASSETS}/Profiling/VineSweep.cs", f"harness: {ASSETS}/Scenes/VinePerf.unity",
                     f"hooks: {ASSETS}/Kit/AssemblyInfo.cs:1:", "docs: docs/features/vines/feature.md",
                     "docs: docs/tasks/001-vine.md"):
        assert expected in out


def test_check_passes_once_they_are_gone(vines):
    remove_leftovers(vines)

    code, out = check(vines)

    assert (code, out.strip()) == (0, "PASS closeout: nothing left (feature vines, 0 kept)")


def test_list_prints_the_same_and_never_fails(vines):
    code, out = check(vines, "--list")

    assert code == 0
    assert out.startswith("LIST closeout: 2 tests, 2 harness, 1 hooks, 2 docs")


def test_keep_leaves_named_files_out(vines):
    remove_leftovers(vines)
    vines.asset("Kit/Tests/EditMode/VineTests.cs", CLEAN_CS)

    code, out = check(vines, "--keep", f"{ASSETS}/Kit/Tests/**")

    assert (code, out.strip()) == (0, "PASS closeout: nothing left (feature vines, 1 kept)")


def test_tests_and_hooks_already_on_main_are_not_listed(repo):
    repo.asset("Old/Tests/OldTests.cs", CLEAN_CS)
    repo.asset("Old/AssemblyInfo.cs", HOOK)
    repo.commit("old tests")
    repo.git("switch", "-q", "main")
    repo.git("merge", "-q", "task")
    repo.git("switch", "-q", "-c", "feature/vines")
    repo.write(f"{ASSETS}/Old/Tests/OldTests.cs", CLEAN_CS + "// more\n")
    repo.write(f"{ASSETS}/Old/AssemblyInfo.cs", HOOK + "// more\n")

    code, out = check(repo)

    assert code == 0, out


def test_changed_shared_harness_is_listed_until_it_matches_main(repo):
    repo.asset("Profiling/FrameSweep.cs", CLEAN_CS)
    repo.commit("shared tool")
    repo.git("switch", "-q", "main")
    repo.git("merge", "-q", "task")
    repo.git("switch", "-q", "-c", "feature/vines")
    repo.write(f"{ASSETS}/Profiling/FrameSweep.cs", CLEAN_CS + "// hook for vines\n")

    code, out = check(repo)

    assert code == 1
    assert f"harness: {ASSETS}/Profiling/FrameSweep.cs (was there before, changed by the feature)" in out
    assert check(repo, "--keep", f"{ASSETS}/Profiling/*")[0] == 0


@pytest.mark.parametrize("line, is_hook", [
    ('[assembly: InternalsVisibleTo("Kit.Editor")]', False),
    ('[assembly: InternalsVisibleTo("Kit.Tests.EditMode")]', True),
    ("internal void ClearForTest() { }", True),
    ("// Test only: skips the fade.", True),
    ("private bool isTested;", False),
    ("private int latestForTestimony;", False),
])
def test_what_counts_as_a_hook(vines, line, is_hook):
    remove_leftovers(vines)
    vines.asset("Kit/Vine.cs", line + "\n")

    assert check(vines)[0] == (1 if is_hook else 0)


@pytest.mark.parametrize("text, is_left", [
    ("Numbers: `docs/features/vines/results.md`.", True),
    ("Steps are in `docs/tasks/001-vine.md`.", True),
    ("Steps were in `001-vine.md` (tag `vines-docs`).", False),
    ("Numbers: `docs/features/vines/results.md` at commit `abc1234`.", False),
    ("See `docs/features/vines-wall/feature.md`.", False),
])
def test_links_to_the_removed_docs(vines, text, is_left):
    remove_leftovers(vines)
    vines.write(f"{ASSETS}/Kit/README.md", text + "\n")

    code, out = check(vines)

    assert code == (1 if is_left else 0), out
    assert ("links: " in out) == is_left


def test_link_to_a_card_that_is_still_there(vines):
    vines.write(f"{ASSETS}/Kit/README.md", "Steps are in `001-vine.md`.\n")

    assert f"links: {ASSETS}/Kit/README.md:1:" in check(vines)[1]


def test_list_shows_changes_no_card_allows_and_check_ignores_them(vines):
    vines.asset("Other/Leaf.mat", "colour\n")

    listed = check(vines, "--list")[1]
    remove_leftovers(vines)

    assert "stray changes (no card allows them)" in listed and f"  {ASSETS}/Other/Leaf.mat\n" in listed
    assert f"  {ASSETS}/Kit/Vine.cs\n" not in listed
    assert check(vines)[0] == 0


def test_without_cards_the_list_shows_changed_unity_content(repo):
    repo.asset("Other/Leaf.mat", "colour\n")
    repo.asset("Other/Code.cs", CLEAN_CS)

    code, out = check(repo, "--list")

    assert code == 0
    assert "(branch task, 0 kept)" in out and f"  {ASSETS}/Other/Leaf.mat\n" in out and "Code.cs" not in out


def test_cards_of_another_feature_are_left_alone(vines):
    vines.write("docs/tasks/002-wall.md", card("vines-wall"))

    assert "002-wall.md" not in check(vines, "--list")[1]


def test_standalone_task_branch_finds_its_own_card(repo):
    repo.write("docs/tasks/097-swaps.md", "# Task 097\n\nBranch: `chore/097-swaps` · Plan: none\n\n## Goal\n")
    repo.write("docs/tasks/098-other.md", "# Task 098\n\nBranch: `chore/097-swaps-more`\n\n## Goal\nAfter `chore/097-swaps`.\n")
    repo.git("switch", "-q", "-c", "chore/097-swaps")

    code, out = check(repo)

    assert (code, out.splitlines()) == (
        1, ["FAIL closeout: 1 docs (branch chore/097-swaps, 0 kept)", "  docs: docs/tasks/097-swaps.md"])


def test_feature_already_on_main(vines):
    vines.git("switch", "-q", "main")
    vines.git("merge", "-q", "--no-ff", "feature/vines", "-m", "merge vines")
    vines.git("switch", "-q", "-c", "chore/closeout")
    vines.asset("Later/Tests/LaterTests.cs", CLEAN_CS)  # another feature's test: not part of this closeout
    vines.commit("later")
    vines.git("rm", "-q", f"{ASSETS}/Profiling/VineSweep.cs", f"{ASSETS}/Profiling/VineSweep.cs.meta")

    code, out = check(vines, "--feature", "vines", "--from", "main^1", "--to", "main")

    assert code == 1
    assert "VineTests.cs" in out and "LaterTests.cs" not in out and "VineSweep.cs" not in out


def test_unknown_feature_is_an_error_not_a_pass(vines):
    code, out = check(vines, "--feature", "vinez")

    assert code == 2
    assert out.startswith("ERROR closeout: no feature 'vinez'")


def test_from_without_to_is_an_error(vines):
    assert check(vines, "--from", "main")[0] == 2
