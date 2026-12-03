---------------------------- MODULE CausalConsensus ----------------------------
(*
  A minimal TLA+ model of the finality rule in specs/03-consensus.md.

  Claim: no execution admits two distinct finalisations at the same height.
  This file is documentation, not evidence: TLC has not been run on it in the
  reference environment. Phase 1 of the roadmap replaces this with a
  machine-checked proof and publishes the transcript.
*)
EXTENDS Naturals, FiniteSets

CONSTANT Validators, Quorum

VARIABLES voted, finalised

vars == <<voted, finalised>>

TypeOK ==
  /\ voted \in [Validators -> SUBSET {0, 1}]
  /\ finalised \in [Validators -> SUBSET {0, 1}]

(* A validator may vote for at most one root per height. *)
CastVote(v, r) ==
  /\ r \in {0, 1}
  /\ v \in Validators
  /\ voted[v] = {}
  /\ voted' = [voted EXCEPT ![v] = {r}]
  /\ UNCHANGED finalised

(* Finality needs a quorum of distinct validators on the same root. *)
Finalise(r) ==
  /\ {v \in Validators : r \in voted[v]} \in Quorum
  /\ finalised' = [v IN Validators |-> {r}]
  /\ UNCHANGED voted

Next == \E v \in Validators, r \in {0, 1} : CastVote(v, r) \/ Finalise(r)

Spec == Init /\ [][Next]_vars

Init ==
  /\ voted = [v \in Validators |-> {}]
  /\ finalised = [v \in Validators |-> {}]

(* Safety: at most one root is ever final at a height. *)
NoTwoFinals ==
  \A a, b \in Validators :
    finalised[a] /= {} /\ finalised[b] /= {} => finalised[a] = finalised[b]

(* Quorum must be a strict majority of any two quorums' intersection. *)
QuorumIsMajority ==
  \A q1, q2 \in Quorum : q1 \cap q2 /= {}

=============================================================================
