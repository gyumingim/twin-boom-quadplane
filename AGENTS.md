# AGENTS.md

이 저장소의 에이전트 지침은 [`CLAUDE.md`](CLAUDE.md) 한 곳에 있다. 다른 AI 도구(Codex, Cursor, Aider 등)도 그 파일을 따른다.

필수 요약:
1. 세션 시작 시 `CLAUDE.md`, `PROGRESS.md`, `design/OWNERSHIP.md`를 읽는다.
2. `design/REQUIREMENTS.md`는 리비전 중 고치지 않는다. 새 요구는 `design/CHANGE_REQUESTS.md`에 적는다.
3. 자기 소유가 아닌 파일은 읽기만 한다.
4. 끝내기 전에 `python tools/verify.py`를 돌려 결과(PASS/FAIL)를 보고하고, 자기 파일만 커밋한다.
