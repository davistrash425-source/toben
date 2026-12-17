import math

SCOPE_WORDS = ["across", "entire", "whole", "all ", "every", "codebase", "system", "platform",
               "end-to-end", "migrate", "migration", "architecture", "architect", "roadmap"]

def scope_features( text ):
    # hand-made features for the router model nv_task_scope.joblib
    lower = text.lower()
    return {
        "log_word_n": math.log1p(len(text.split())),
        "has_question": 1 if "?" in text else 0,
        "scope_words": sum(1 for w in SCOPE_WORDS if w in lower),
    }

def message_features( text ):
    return{
        "word_n": len(text.split()),
        "has_code_block": 1 if "```" in text else 0,
        "has_question": 1 if "?" in text else 0
    }
    
def build_table( rows ):
    X = []
    y = []
    
    for row in rows:
        X.append( list(message_features(row["message"]).values()) )
        y.append( row["tier"] )
        
    return X, y

def build_nv_class_table( rows ):
    X = []
    y = []
    for row in rows:
        X.append(list(row["features"].values()))
        y.append(row["tier"])
        
    return X, y

def build_nv_task_table( rows ):
    X = []
    y = []
    for row in rows:
        X.append(list(row["task_types"].values()))
        y.append(row["tier"])
        
    return X, y