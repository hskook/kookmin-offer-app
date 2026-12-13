"""탭 모듈 등록 — 순서가 곧 상단 메뉴 순서. 각 모듈은 TAB_LABEL, TAB_ICON, render(ctx) 를 가진다."""
from tabs import guide, manual, offer, overview, performance, project, reliability, retention

TABS = [overview, offer, performance, retention, reliability, guide, manual, project]
