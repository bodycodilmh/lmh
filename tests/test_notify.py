"""step-07 알림 명령 구성 테스트 (실제 알림 표시 안 함)."""

from saramin.notify import build_command


def test_build_command_uses_osascript():
    cmd = build_command("사람인 크롤러", "세션 만료")
    assert cmd[0] == "osascript"
    assert cmd[1] == "-e"
    assert "세션 만료" in cmd[2]
    assert "사람인 크롤러" in cmd[2]


def test_build_command_escapes_double_quotes():
    # 내부 큰따옴표는 작은따옴표로 치환되어 명령이 깨지지 않는다
    cmd = build_command('a"b', 'c"d')
    assert "c'd" in cmd[2]
    assert "a'b" in cmd[2]
