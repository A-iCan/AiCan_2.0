export var InputMode;
(function (InputMode) {
    InputMode[InputMode["None"] = 0] = "None";
    InputMode[InputMode["Camera"] = 1] = "Camera";
    InputMode[InputMode["Screen"] = 2] = "Screen";
})(InputMode || (InputMode = {}));
// Phase 6B: Opponent archetype (re-exported for convenience)
export var OpponentArchetype;
(function (OpponentArchetype) {
    OpponentArchetype["Aggressive"] = "AGGRESSIVE";
    OpponentArchetype["Conservative"] = "CONSERVATIVE";
    OpponentArchetype["Balanced"] = "BALANCED";
    OpponentArchetype["Adaptive"] = "ADAPTIVE";
    OpponentArchetype["Unknown"] = "UNKNOWN";
})(OpponentArchetype || (OpponentArchetype = {}));
