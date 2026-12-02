---------------------------- MODULE StaleReadExample ----------------------------
(***************************************************************************)
(* 예약 1건의 날짜 변경 요청 상태(reserve.date_change_request_status)와      *)
(* 미응답 요청 이력(responded_at IS NULL)을 추상화한 모델.                    *)
(*                                                                         *)
(* 다른 경로(고객 요청/어드민 요청/승인/거절/철회/취소)는 모두 예약 행을      *)
(* FOR UPDATE로 잠그고 최신 값을 읽으므로 원자적 한 스텝으로 둔다.            *)
(*                                                                         *)
(* 수동 예약일 변경(runReservationDateChange):                               *)
(*  - LOCKED_ADMIN = FALSE : 어드민은 트랜잭션 밖에서 읽은 스냅샷으로 상태를  *)
(*    결정한다(MRead -> MCommit 두 스텝, 그 사이에 다른 트랜잭션 끼어듦).     *)
(*    Sequelize save()는 바뀐(dirty) 컬럼만 UPDATE 하므로 스냅샷 기준으로     *)
(*    상태를 안 바꾸면 DB 값은 그대로 남는다. 이력 UPDATE는 커밋 시점 최신    *)
(*    행에 적용된다(InnoDB current read).                                   *)
(*  - LOCKED_ADMIN = TRUE  : 트랜잭션 안에서 예약을 잠그고 최신 값으로 결정.  *)
(* 파트너 경로는 이미 잠금 후 재조회하므로 항상 원자적 스텝(MPartner).        *)
(***************************************************************************)
EXTENDS Naturals

CONSTANTS MODE, MAX_OPEN
\* MODE = "old"      : 변경 전. 수동 변경이 요청 상태·이력을 건드리지 않는다.
\*        "unlocked" : 커밋 66cf33217c7. 어드민은 트랜잭션 밖 스냅샷으로 결정.
\*        "locked"   : 어드민도 트랜잭션 안에서 예약을 잠그고 최신 값으로 결정.
LOCKED_ADMIN == MODE = "locked"

NONE == "NONE"
UR == "USER_REQUESTED"
AR == "ADMIN_REQUESTED"
CL == "CLOSED"
RJ == "REJECTED"
RS == "REJECTED_SILENTLY"
Statuses == {NONE, UR, AR, CL, RJ, RS}
Ongoing == {UR, AR}
Rejected == {RJ, RS}

\* 엔티티 규칙 closeDateChangeRequestOnManualDateChange
CloseOnManual(s) == IF s \in {NONE, CL} THEN s ELSE CL

VARIABLES
  st,          \* DB의 date_change_request_status
  openUser,    \* 미응답 USER 이력 수
  openAdmin,   \* 미응답 ADMIN 이력 수
  canceled,    \* 예약 취소 여부
  pc,          \* 어드민 수동 변경 진행 상태: "idle" | "read"
  snap,        \* 어드민이 트랜잭션 밖에서 읽은 상태 스냅샷
  rejBeforeManual, \* 수동 변경 커밋 시점에 이미 존재하던 거절 상태가 살아남았는가
  noneBecameClosed \* 요청이 없던(NONE) 예약이 수동 변경으로 CLOSED가 되었는가

vars == <<st, openUser, openAdmin, canceled, pc, snap, rejBeforeManual, noneBecameClosed>>

Init ==
  /\ st = NONE /\ openUser = 0 /\ openAdmin = 0 /\ canceled = FALSE
  /\ pc = "idle" /\ snap = NONE
  /\ rejBeforeManual = FALSE /\ noneBecameClosed = FALSE

Unchanged_Manual == UNCHANGED <<pc, snap, rejBeforeManual, noneBecameClosed>>

\* ---- 기존 경로(모두 예약 행 잠금, 원자적) ----
UserRequest ==               \* sendReservationDateChangeRequestByUser (신규 요청)
  /\ ~canceled /\ st \notin Ongoing /\ openUser < MAX_OPEN
  /\ st' = UR /\ openUser' = openUser + 1
  /\ UNCHANGED <<openAdmin, canceled>> /\ Unchanged_Manual

UserRespondToAdmin ==        \* 어드민 제안에 대한 고객 응답
  /\ ~canceled /\ st = AR /\ openAdmin > 0 /\ openUser < MAX_OPEN
  /\ st' = UR /\ openUser' = openUser + 1 /\ openAdmin' = openAdmin - 1
  /\ UNCHANGED canceled /\ Unchanged_Manual

AdminRequest ==              \* sendReservationDateChangeRequestByAdmin
  /\ ~canceled /\ st \notin Ongoing /\ openAdmin < MAX_OPEN
  /\ st' = AR /\ openAdmin' = openAdmin + 1
  /\ UNCHANGED <<openUser, canceled>> /\ Unchanged_Manual

Approve ==                   \* applyReservationDateChangeRequest (requestHistoryId 필수)
  /\ st \in Ongoing /\ openUser > 0
  /\ st' = CL /\ openUser' = openUser - 1
  /\ UNCHANGED <<openAdmin, canceled>> /\ Unchanged_Manual

Reject(silent, withId) ==    \* rejectReservationDateChangeRequest (id는 구 어드민 호환으로 생략 가능)
  /\ st \in Ongoing
  /\ withId => openUser > 0
  /\ st' = IF silent THEN RS ELSE RJ
  /\ openUser' = IF withId THEN openUser - 1 ELSE openUser
  /\ UNCHANGED <<openAdmin, canceled>> /\ Unchanged_Manual

Withdraw ==                  \* withdrawReservationDateChangeRequest
  /\ st = AR /\ openAdmin > 0
  /\ st' = NONE /\ openAdmin' = openAdmin - 1
  /\ UNCHANGED <<openUser, canceled>> /\ Unchanged_Manual

Cancel ==                    \* setCanceled: 진행 중이면 CLOSED, 이력은 손대지 않음
  /\ ~canceled
  /\ canceled' = TRUE
  /\ st' = IF st \in Ongoing THEN CL ELSE st
  /\ UNCHANGED <<openUser, openAdmin>> /\ Unchanged_Manual

\* ---- 수동 예약일 변경 ----
ManualEffect(decidedFrom) ==
  LET newSt == IF CloseOnManual(decidedFrom) # decidedFrom
                 THEN CloseOnManual(decidedFrom)   \* dirty -> UPDATE
                 ELSE st                           \* 변경 없음 -> DB 값 유지
  IN /\ st' = IF MODE = "old" THEN st ELSE newSt
     /\ IF MODE = "old" THEN UNCHANGED <<openUser, openAdmin>>
        ELSE openUser' = 0 /\ openAdmin' = 0      \* markAllUnrespondedAsResponded
     /\ rejBeforeManual' = (rejBeforeManual \/ st' \in Rejected)
     /\ noneBecameClosed' = (noneBecameClosed \/ (st = NONE /\ st' = CL))

MRead ==                     \* 어드민: 트랜잭션 밖 조회
  /\ pc = "idle"
  /\ pc' = "read"
  /\ snap' = st
  /\ UNCHANGED <<st, openUser, openAdmin, canceled, rejBeforeManual, noneBecameClosed>>

MCommit ==                   \* 어드민: 저장 트랜잭션
  /\ pc = "read"
  /\ ManualEffect(IF LOCKED_ADMIN THEN st ELSE snap)
  /\ pc' = "idle" /\ snap' = NONE
  /\ UNCHANGED canceled

MPartner ==                  \* 파트너: 잠금 후 재조회 (원자적)
  /\ ManualEffect(st)
  /\ UNCHANGED <<canceled, pc, snap>>

Next ==
  \/ UserRequest \/ UserRespondToAdmin \/ AdminRequest \/ Approve
  \/ \E s \in BOOLEAN, w \in BOOLEAN : Reject(s, w)
  \/ Withdraw \/ Cancel
  \/ MRead \/ MCommit \/ MPartner

Spec == Init /\ [][Next]_vars

\* ---- 불변식 ----
TypeOK ==
  /\ st \in Statuses /\ openUser \in 0..MAX_OPEN /\ openAdmin \in 0..MAX_OPEN
  /\ pc \in {"idle", "read"} /\ snap \in Statuses

\* (1) 진행 중 상태면 그 상태를 해소할 미응답 이력이 있어야 한다.
\*     없으면 승인(requestHistoryId 필수)·철회가 막히고, 파트너 알림은 PROCESSED로 보이며
\*     미응답 리마인드도 끊겨, 고객에게 "요청 중" 표시가 영구히 남는다.
OngoingHasOpenHistory ==
  /\ st = UR => openUser > 0
  /\ st = AR => openAdmin > 0

\* (2) 목표: 수동 변경 커밋 직후, 그 이전의 거절 상태가 살아남지 않는다.
NoRejectionSurvivesManual == ~rejBeforeManual

\* (3) 요구 동작: 요청이 없던 예약(NONE)은 수동 변경으로 상태가 생기지 않는다.
NoneStaysNone == ~noneBecameClosed
=============================================================================
