# claude-checkup

Claude Code 세션 기록에서 반복된 교정을 찾아 CLAUDE.md로 승격시키는 정기검진 스킬입니다.

Claude Code를 오래 쓰면 같은 말을 반복하게 됩니다. "그렇게 말고 이렇게", "지난번에도
말했잖아" — 이런 교정은 그 세션이 끝나면 사라지고, 다음 세션에서 처음부터 다시
시작됩니다. `/checkup`은 쌓인 대화 기록을 훑어 반복된 교정과 마찰을 찾아내고, CLAUDE.md에
박을 문구를 제안합니다. 한 번 승격된 교훈은 모든 세션에 적용됩니다.

## 작동 방식

세션 transcript는 세션당 수 MB짜리 JSONL이라 그대로 읽히면 컨텍스트와 토큰이 순식간에
사라집니다. checkup은 3단계로 이 비용을 없앱니다.

1. **로컬 압축** — 표준 라이브러리만 쓰는 `digest.py`가 transcript에서 사용자 발화,
   직전 답변 맥락, 도구 에러만 남깁니다. 수 MB가 수십 KB로 줄어듭니다. 이 단계는 LLM을
   호출하지 않습니다.
2. **병렬 추출** — 압축된 다이제스트만 서브에이전트에 나눠 보내 교훈 후보를 걷어옵니다.
   모델에 전달되는 것은 이 다이제스트뿐이고, 원본 transcript 전체는 올라가지 않습니다.
3. **승격 판단** — 후보 목록만 읽고 진짜 교훈을 골라 CLAUDE.md 반영안으로 제안합니다.
   승인 없이는 아무것도 고치지 않습니다.

지난 실행 시점을 기억하므로(`~/.claude/checkup-state.json`) 두 번째부터는 새 세션만
증분으로 분석합니다.

## 설치

```bash
git clone https://github.com/rainstorm0907/claude-checkup.git
ln -s "$(pwd)/claude-checkup/skills/checkup" ~/.claude/skills/checkup
```

또는 clone 없이 복사해도 됩니다:

```bash
cp -r claude-checkup/skills/checkup ~/.claude/skills/checkup
```

## 사용

Claude Code 세션에서:

```
/checkup
```

첫 실행이면 분석 범위(기본 최근 7일)를 물어보고, 이후에는 지난 실행 이후의 새 세션만
분석합니다. 끝나면 분석한 세션 수, 발견한 교훈 후보, CLAUDE.md 반영 제안을 보고합니다.

`digest.py`는 단독으로도 쓸 수 있습니다:

```bash
python3 skills/checkup/scripts/digest.py ~/.claude/projects/<프로젝트>/<세션ID>.jsonl digest.md
```

## 번들 `/doctor`와 다른 점

Claude Code에 내장된 `/doctor`는 Claude Code 자체의 설치와 설정을 진단합니다.
`/checkup`은 그 아래층 — 당신과 Claude 사이에 쌓인 대화 기록을 진단합니다. 반복된
교정이 CLAUDE.md로 승격됐는지가 검사 대상입니다.

## 요구사항

- Claude Code (스킬 기능 지원 버전)
- Python 3.9+ (표준 라이브러리만 사용, 추가 설치 없음)

transcript JSONL은 Claude Code 내부 포맷이라 버전에 따라 구조가 바뀔 수 있습니다.
`digest.py`는 해석할 수 없는 레코드를 조용히 건너뛰므로 깨지지는 않지만, 포맷이 크게
바뀌면 추출량이 줄어들 수 있습니다.

## 라이선스

MIT
