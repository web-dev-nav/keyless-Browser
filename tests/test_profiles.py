from keyless_browser.profile_manager import list_profiles, main
from keyless_browser.profiles import profile_directory


def test_list_only_valid_profile_directories(tmp_path, capsys):
    assert list_profiles(tmp_path / 'not-created') == []
    assert not (tmp_path / 'not-created').exists()
    profile_directory('zulu', root=tmp_path)
    profile_directory('Alpha', root=tmp_path)
    (tmp_path / 'bad.name').mkdir()
    (tmp_path / 'file').write_text('not a profile')
    assert list_profiles(tmp_path) == ['Alpha', 'zulu']
    assert main(['--root', str(tmp_path), '--list']) == 0
    assert capsys.readouterr().out == 'Alpha\nzulu\n'
