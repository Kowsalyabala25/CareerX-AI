from sqlalchemy.orm import Session

from app.data.aptitude_questions import APTITUDE_QUESTIONS
from app.data.dsa_coding_problems import DSA_CODING_PROBLEMS
from app.data.dsa_questions import DSA_QUESTIONS
from app.data.java_questions import JAVA_QUESTIONS
from app.models.assessment import QuestionBankItem
from app.models.coding import CodingProblem
from app.models.gamification import Badge, GamifiedChallenge
from app.models.quiz import Quiz, QuizQuestion


def seed_coding_problems(db: Session) -> None:
    """Idempotently seed all 50+ DSA coding problems without duplicates."""
    existing_by_slug = {
        p.slug: p for p in db.query(CodingProblem).all()
    }
    for item in DSA_CODING_PROBLEMS:
        slug = item["slug"]
        if slug in existing_by_slug:
            existing_by_slug[slug].subtopic = item.get("subtopic", "Core Patterns")
            continue
        db.add(CodingProblem(**item))
    db.flush()


def seed_question_bank(db: Session) -> None:
    """Idempotently seed 50+ Java, 50+ DSA, and 50+ Aptitude questions into question_bank."""
    existing_uids = {
        uid for (uid,) in db.query(QuestionBankItem.uid).all()
    }

    datasets = [
        ("Java", JAVA_QUESTIONS),
        ("DSA", DSA_QUESTIONS),
        ("Aptitude", APTITUDE_QUESTIONS),
    ]
    for category, items in datasets:
        for q in items:
            if q["uid"] in existing_uids:
                continue
            existing_uids.add(q["uid"])
            db.add(
                QuestionBankItem(
                    uid=q["uid"],
                    category=category,
                    topic=q["topic"],
                    subtopic=q["subtopic"],
                    difficulty=q["difficulty"],
                    prompt=q["prompt"],
                    code_snippet=q.get("code_snippet", ""),
                    options=q["options"],
                    correct_option_index=q["correct_option_index"],
                    explanation=q["explanation"],
                    mistake_tag=q.get("subtopic", "Conceptual Gap"),
                )
            )
    db.flush()


def seed_quizzes(db: Session) -> None:
    if db.query(Quiz).count() > 0:
        return

    quizzes_data = [
        {
            "slug": "aptitude-quant-sprint",
            "title": "Quantitative & Probability Sprint",
            "category": "aptitude",
            "topic": "Probability & Permutations",
            "difficulty": "intermediate",
            "duration_minutes": 8,
            "description": "Timed placement aptitude test covering probability, combinatorics, ratios, and work-rate problems.",
            "xp_reward": 60,
            "questions": [
                {
                    "prompt": "Two fair dice are thrown simultaneously. What is the probability of getting a sum equal to 8?",
                    "options": ["1/6", "5/36", "7/36", "1/9"],
                    "correct_option_index": 1,
                    "explanation": "Favorable pairs summing to 8 are (2,6), (3,5), (4,4), (5,3), (6,2) -> 5 out of 36 outcomes.",
                    "topic": "Probability & Permutations",
                    "mistake_tag": "Sample Space Counting",
                },
                {
                    "prompt": "In how many distinct ways can the letters of the word 'LEADER' be arranged?",
                    "options": ["720", "360", "180", "120"],
                    "correct_option_index": 1,
                    "explanation": "LEADER has 6 letters where 'E' repeats twice: 6! / 2! = 720 / 2 = 360.",
                    "topic": "Probability & Permutations",
                    "mistake_tag": "Repeated Elements Permutation",
                },
                {
                    "prompt": "Pipe A fills a tank in 12 hours and Pipe B fills it in 15 hours. If both are opened together, how long will they take?",
                    "options": ["6 hours 40 mins", "6 hours 30 mins", "7 hours", "5 hours 45 mins"],
                    "correct_option_index": 0,
                    "explanation": "Combined rate = 1/12 + 1/15 = 9/60 = 3/20 per hour -> 20/3 hours = 6h 40m.",
                    "topic": "Time & Work",
                    "mistake_tag": "Fraction Rate Inversion",
                },
                {
                    "prompt": "A train 180m long passes a pole in 9 seconds. What is its speed in km/hr?",
                    "options": ["64 km/hr", "72 km/hr", "80 km/hr", "68 km/hr"],
                    "correct_option_index": 1,
                    "explanation": "Speed = 180/9 = 20 m/s. Multiply by 18/5 -> 20 * 18 / 5 = 72 km/hr.",
                    "topic": "Speed & Distance",
                    "mistake_tag": "Unit Conversion m/s to km/h",
                },
                {
                    "prompt": "If the price of a laptop rises by 25%, by what percentage must usage/budget share drop to keep spend constant?",
                    "options": ["25%", "20%", "15%", "16.67%"],
                    "correct_option_index": 1,
                    "explanation": "Reduction % = (25 / 125) * 100 = 20%.",
                    "topic": "Percentages & Ratios",
                    "mistake_tag": "Base Value Confusion",
                },
            ],
        },
        {
            "slug": "aptitude-logical-reasoning",
            "title": "Logical Reasoning & Analytical Puzzles",
            "category": "aptitude",
            "topic": "Logical Reasoning",
            "difficulty": "beginner",
            "duration_minutes": 8,
            "description": "Number series, syllogisms, blood relations, and seating deduction questions seen in campus drives.",
            "xp_reward": 50,
            "questions": [
                {
                    "prompt": "Find the next term in the series: 3, 7, 15, 31, 63, ?",
                    "options": ["125", "127", "128", "121"],
                    "correct_option_index": 1,
                    "explanation": "Each term follows (prev * 2) + 1: 63 * 2 + 1 = 127.",
                    "topic": "Logical Reasoning",
                    "mistake_tag": "Series Pattern Recognition",
                },
                {
                    "prompt": "Statements: All compilers are tools. Some tools are slow. Conclusion I: Some compilers are slow. Conclusion II: Some tools are compilers.",
                    "options": ["Only I follows", "Only II follows", "Both follow", "Neither follows"],
                    "correct_option_index": 1,
                    "explanation": "Since all compilers are tools, some tools must be compilers (II follows). Slowness need not intersect compilers.",
                    "topic": "Logical Reasoning",
                    "mistake_tag": "Syllogism Venn Overlap",
                },
                {
                    "prompt": "Pointing to a photograph, Rohan says, 'She is the daughter of my grandfather's only son.' How is she related to Rohan?",
                    "options": ["Cousin", "Aunt", "Sister", "Niece"],
                    "correct_option_index": 2,
                    "explanation": "Grandfather's only son is Rohan's father. His father's daughter is Rohan's sister.",
                    "topic": "Logical Reasoning",
                    "mistake_tag": "Relation Tree Mapping",
                },
                {
                    "prompt": "In a certain code, 'CLOUD' is written as 'DMPVE'. How is 'STACK' written?",
                    "options": ["TUBDL", "TUBCL", "TUBDM", "RUBDL"],
                    "correct_option_index": 0,
                    "explanation": "Each letter shifts +1 in alphabetical order -> TUBDL.",
                    "topic": "Logical Reasoning",
                    "mistake_tag": "Cipher Shift Offset",
                },
            ],
        },
        {
            "slug": "programming-polyglot-core",
            "title": "Programming Core: Python, Java & C++",
            "category": "programming",
            "topic": "Programming Semantics",
            "difficulty": "intermediate",
            "duration_minutes": 10,
            "description": "Assess language internals, memory behavior, time complexity, and OOP principles.",
            "xp_reward": 65,
            "questions": [
                {
                    "prompt": "What is the worst-case time complexity of inserting n elements into a balanced Binary Search Tree (AVL / Red-Black)?",
                    "options": ["O(n)", "O(n log n)", "O(n^2)", "O(log n)"],
                    "correct_option_index": 1,
                    "explanation": "Each insertion into a self-balancing BST takes O(log n), so n insertions take O(n log n).",
                    "topic": "Trees & Complexity",
                    "mistake_tag": "Per-Op vs Total Complexity",
                },
                {
                    "prompt": "What does Python output for: a = [1, 2]; b = a; b.append(3); print(len(a))?",
                    "code_snippet": "a = [1, 2]\nb = a\nb.append(3)\nprint(len(a))",
                    "options": ["2", "3", "TypeError", "None"],
                    "correct_option_index": 1,
                    "explanation": "Lists are mutable and `b = a` binds another reference to the same list object, so `len(a)` becomes 3.",
                    "topic": "Programming Semantics",
                    "mistake_tag": "Reference Aliasing",
                },
                {
                    "prompt": "In Java, which keyword prevents a method from being overridden in subclasses?",
                    "options": ["static", "abstract", "final", "volatile"],
                    "correct_option_index": 2,
                    "explanation": "Declaring a method `final` prevents subclasses from overriding it.",
                    "topic": "OOP & Java",
                    "mistake_tag": "Java Modifier Semantics",
                },
                {
                    "prompt": "In C++, why should a base class with virtual methods have a virtual destructor?",
                    "options": [
                        "To speed up heap allocation",
                        "To ensure derived class destructors run when deleting via base pointer",
                        "To allow multiple inheritance without templates",
                        "To prevent copy constructors",
                    ],
                    "correct_option_index": 1,
                    "explanation": "Without a virtual destructor, `delete basePtr` skips derived destructors and leaks resources.",
                    "topic": "C++ Internals",
                    "mistake_tag": "Virtual Dispatch & Memory",
                },
                {
                    "prompt": "Which data structure best implements an LRU Cache with O(1) get and put?",
                    "options": [
                        "Min-Heap + Array",
                        "Hash Map + Doubly Linked List",
                        "Trie + Stack",
                        "Binary Search Tree + Queue",
                    ],
                    "correct_option_index": 1,
                    "explanation": "Hash Map gives O(1) key lookup while a Doubly Linked List supports O(1) node promotion and eviction.",
                    "topic": "Data Structures",
                    "mistake_tag": "Data Structure Pairing",
                },
            ],
        },
        {
            "slug": "technical-cs-fundamentals",
            "title": "CS Fundamentals: DBMS, OS & Networks",
            "category": "technical",
            "topic": "DBMS Concurrency & Indexing",
            "difficulty": "intermediate",
            "duration_minutes": 10,
            "description": "Core Computer Science MCQs covering SQL indexing, ACID, OS deadlocks, and HTTP/TCP.",
            "xp_reward": 70,
            "questions": [
                {
                    "prompt": "Which B+ Tree property makes it superior to a standard Binary Search Tree for database disk indexing?",
                    "options": [
                        "Data records live in internal nodes",
                        "High branching factor reduces disk I/O depth and leaves are linked for range scans",
                        "It requires no rebalancing on deletes",
                        "It uses O(1) hash buckets",
                    ],
                    "correct_option_index": 1,
                    "explanation": "B+ Trees pack many keys per disk page (high fan-out) and link leaf pages sequentially.",
                    "topic": "DBMS Concurrency & Indexing",
                    "mistake_tag": "Index Structure Tradeoffs",
                },
                {
                    "prompt": "Which ACID property guarantees that once a transaction commits, its updates survive a power failure?",
                    "options": ["Atomicity", "Consistency", "Isolation", "Durability"],
                    "correct_option_index": 3,
                    "explanation": "Durability ensures committed transactions persist across crashes.",
                    "topic": "DBMS Concurrency & Indexing",
                    "mistake_tag": "ACID Definitions",
                },
                {
                    "prompt": "Which of the following is NOT one of Coffman's 4 necessary conditions for deadlock?",
                    "options": ["Mutual Exclusion", "Hold and Wait", "Preemption", "Circular Wait"],
                    "correct_option_index": 2,
                    "explanation": "Deadlock requires *No Preemption* (not Preemption).",
                    "topic": "Operating Systems",
                    "mistake_tag": "Deadlock Conditions",
                },
                {
                    "prompt": "Which HTTP status code specifically indicates an authentication failure (missing/invalid credentials)?",
                    "options": ["400 Bad Request", "401 Unauthorized", "403 Forbidden", "409 Conflict"],
                    "correct_option_index": 1,
                    "explanation": "401 Unauthorized signals unauthenticated credentials; 403 Forbidden means insufficient permissions.",
                    "topic": "Computer Networks",
                    "mistake_tag": "HTTP 401 vs 403",
                },
            ],
        },
    ]

    for q_data in quizzes_data:
        questions = q_data.pop("questions")
        quiz = Quiz(**q_data)
        db.add(quiz)
        db.flush()
        for idx, item in enumerate(questions):
            db.add(
                QuizQuestion(
                    quiz_id=quiz.id,
                    prompt=item["prompt"],
                    code_snippet=item.get("code_snippet", ""),
                    options=item["options"],
                    correct_option_index=item["correct_option_index"],
                    explanation=item["explanation"],
                    topic=item["topic"],
                    mistake_tag=item["mistake_tag"],
                    order_index=idx,
                )
            )
    db.flush()


def seed_gamification(db: Session) -> None:
    if db.query(Badge).count() == 0:
        badges = [
            Badge(code="first_solve", name="First Green Build", description="Pass all test cases on your first coding problem.", icon_name="code", xp_bonus=30),
            Badge(code="polyglot_coder", name="Polyglot Engineer", description="Solve coding problems in at least 2 different languages.", icon_name="layers", xp_bonus=60),
            Badge(code="quiz_ace", name="Assessment Ace", description="Score 80% or higher on any timed quiz or topic assessment.", icon_name="award", xp_bonus=50),
            Badge(code="bug_hunter", name="Bug Hunter", description="Win a Debugging or Identify-the-Error challenge.", icon_name="bug", xp_bonus=45),
            Badge(code="output_oracle", name="Output Oracle", description="Predict the exact output in a Find-the-Output challenge.", icon_name="terminal", xp_bonus=40),
            Badge(code="streak_builder", name="Consistency Streak", description="Maintain a 5+ day active learning streak.", icon_name="flame", xp_bonus=50),
        ]
        db.add_all(badges)
        db.flush()

    if db.query(GamifiedChallenge).count() == 0:
        challenges = [
            GamifiedChallenge(
                slug="daily-subarray-sum-k",
                title="Daily Challenge: Count Subarrays With Sum K",
                challenge_type="daily_coding",
                language="python",
                difficulty="intermediate",
                topic="Hashing",
                prompt="Given n, target k, and an array of n integers, print the count of contiguous subarrays summing to k.",
                code_snippet="n, k = map(int, input().split())\nnums = list(map(int, input().split()))\n# TODO: prefix sums + hash map\n",
                test_cases=[
                    {"input": "3 2\n1 1 1\n", "expected": "2", "is_hidden": False},
                    {"input": "3 3\n1 2 3\n", "expected": "2", "is_hidden": False},
                    {"input": "4 0\n1 -1 1 -1\n", "expected": "4", "is_hidden": True},
                ],
                explanation="Track running prefix_sum frequencies starting with {0: 1}. Add freq[prefix_sum - k] at each step.",
                xp_reward=80,
                is_daily_featured=True,
            ),
            GamifiedChallenge(
                slug="debug-binary-search-bounds",
                title="Debug Quest: Fix Off-by-One Binary Search",
                challenge_type="debugging",
                language="python",
                difficulty="beginner",
                topic="Searching & Sorting",
                prompt="Fix the buggy binary search lines so it prints the 0-based index of k or -1.",
                code_snippet=(
                    "n, k = map(int, input().split())\n"
                    "arr = list(map(int, input().split()))\n"
                    "low, high = 0, n - 1\n"
                    "ans = -1\n"
                    "while low < high:\n"
                    "    mid = (low + high) // 2\n"
                    "    if arr[mid] == k:\n"
                    "        ans = mid\n"
                    "        break\n"
                    "    elif arr[mid] < k:\n"
                    "        low = mid\n"
                    "    else:\n"
                    "        high = mid - 1\n"
                    "print(ans)\n"
                ),
                test_cases=[
                    {"input": "5 9\n1 3 5 7 9\n", "expected": "4", "is_hidden": False},
                    {"input": "1 5\n5\n", "expected": "0", "is_hidden": False},
                    {"input": "4 6\n2 4 8 10\n", "expected": "-1", "is_hidden": True},
                ],
                explanation="Use `while low <= high:` and `low = mid + 1`.",
                xp_reward=65,
                is_daily_featured=False,
            ),
            GamifiedChallenge(
                slug="debug-cpp-palindrome-bug",
                title="Debug Quest: Fix C++ Palindrome Check",
                challenge_type="debugging",
                language="cpp",
                difficulty="beginner",
                topic="Strings",
                prompt="Fix the two bugs in this C++ palindrome checker so it prints YES or NO.",
                code_snippet=(
                    "#include <iostream>\n#include <string>\nusing namespace std;\n\nint main() {\n"
                    "    string s; cin >> s;\n    int l = 0, r = (int)s.size();\n    bool ok = true;\n"
                    "    while (l < r) {\n        if (s[l] != s[r]) { ok = false; break; }\n        l++; r++;\n    }\n"
                    "    cout << (ok ? \"YES\" : \"NO\") << endl;\n    return 0;\n}\n"
                ),
                test_cases=[
                    {"input": "racecar\n", "expected": "YES", "is_hidden": False},
                    {"input": "careerx\n", "expected": "NO", "is_hidden": False},
                    {"input": "a\n", "expected": "YES", "is_hidden": True},
                ],
                explanation="Initialize `r = (int)s.size() - 1` and decrement `r--`.",
                xp_reward=65,
                is_daily_featured=False,
            ),
            GamifiedChallenge(
                slug="output-python-default-arg",
                title="Find the Output: Python Mutable Default Trap",
                challenge_type="find_output",
                language="python",
                difficulty="intermediate",
                topic="Programming Semantics",
                prompt="Predict the exact printed output of the Python snippet below.",
                code_snippet="def add_item(x, bucket=[]):\n    bucket.append(x)\n    return bucket\n\na = add_item(1)\nb = add_item(2)\nprint(a, b)\n",
                options=["[1] [2]", "[1, 2] [1, 2]", "[1] [1, 2]", "TypeError: mutable default"],
                correct_option_index=1,
                explanation="Default arguments in Python are evaluated once at function definition time.",
                xp_reward=45,
                is_daily_featured=False,
            ),
            GamifiedChallenge(
                slug="output-c-pointer-increment",
                title="Find the Output: C Pointer & Post-Increment",
                challenge_type="find_output",
                language="c",
                difficulty="intermediate",
                topic="C Internals",
                prompt="What will the following C program print to stdout?",
                code_snippet="#include <stdio.h>\nint main(void) {\n    int a[] = {10, 20, 30, 40};\n    int *p = a;\n    printf(\"%d \", *p++);\n    printf(\"%d\\n\", *++p);\n    return 0;\n}\n",
                options=["10 20", "20 30", "10 30", "11 21"],
                correct_option_index=2,
                explanation="`*p++` prints 10 then advances p to a[1]; `*++p` advances p to a[2] then prints 30.",
                xp_reward=50,
                is_daily_featured=False,
            ),
            GamifiedChallenge(
                slug="output-java-integer-cache",
                title="Find the Output: Java Integer Cache",
                challenge_type="find_output",
                language="java",
                difficulty="advanced",
                topic="OOP & Java",
                prompt="Predict the output of the Java snippet below.",
                code_snippet="Integer x = 100, y = 100;\nInteger p = 200, q = 200;\nSystem.out.println((x == y) + \" \" + (p == q));\n",
                options=["true true", "false false", "true false", "false true"],
                correct_option_index=2,
                explanation="Java caches boxed Integers in [-128, 127].",
                xp_reward=55,
                is_daily_featured=False,
            ),
            GamifiedChallenge(
                slug="error-c-dangling-pointer",
                title="Identify the Error: C Stack Pointer Bug",
                challenge_type="identify_error",
                language="c",
                difficulty="intermediate",
                topic="C Internals",
                prompt="Identify the critical defect in this C function.",
                code_snippet="int* make_array(int val) {\n    int arr[3] = {val, val + 1, val + 2};\n    return arr;\n}\n",
                options=[
                    "Array initialization syntax is invalid in C",
                    "Returning pointer to local stack-allocated array causes dangling pointer / UB",
                    "Integer overflow on val + 2",
                    "Missing void parameter in function signature",
                ],
                correct_option_index=1,
                explanation="`arr` is reclaimed when `make_array` returns.",
                xp_reward=50,
                is_daily_featured=False,
            ),
            GamifiedChallenge(
                slug="error-java-concurrent-mod",
                title="Identify the Error: Java Collection Loop",
                challenge_type="identify_error",
                language="java",
                difficulty="intermediate",
                topic="OOP & Java",
                prompt="What goes wrong at runtime when executing this Java loop on `[1, 2, 3, 4]`?",
                code_snippet="List<Integer> list = new ArrayList<>(List.of(1, 2, 3, 4));\nfor (Integer n : list) {\n    if (n % 2 == 0) list.remove(n);\n}\n",
                options=[
                    "NullPointerException on modulo check",
                    "ConcurrentModificationException from structural modification during enhanced for-loop",
                    "IndexOutOfBoundsException at index 4",
                    "Infinite loop because Integer is immutable",
                ],
                correct_option_index=1,
                explanation="Use `list.removeIf(...)` or `Iterator.remove()` instead of modifying directly inside for-each.",
                xp_reward=50,
                is_daily_featured=False,
            ),
        ]
        db.add_all(challenges)
        db.flush()


def seed_all_stage2_content(db: Session) -> None:
    seed_coding_problems(db)
    seed_question_bank(db)
    seed_quizzes(db)
    seed_gamification(db)
    db.commit()
