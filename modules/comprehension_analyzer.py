# ============================================================
# COMPREHENSION ANALYZER V3
# ============================================================
#
# Purpose:
# - Store prepared reading assessments
# - Compare student answers with known correct answers
# - Diagnose comprehension by question type
# - Return structured results for individual/class reports
#
# IMPORTANT:
# Reading comprehension is assessed separately from the
# student's writing sample.
#
# Each assessment contains:
# - 4 Detail / Explicit Information questions
# - 4 Main Idea questions
# - 4 Inference questions
# - 4 Vocabulary in Context questions
#
# Total = 16 questions per assessment
# ============================================================


# ============================================================
# ASSESSMENT BANK
# ============================================================

ASSESSMENTS = {

    # ========================================================
    # ASSESSMENT 1
    # ========================================================

    "A1": {

        "title": "A Day at the Community Garden",

        "passage": """
Every Saturday morning, Maya visits the community garden near her
home. The garden was created three years ago when local residents
decided to turn an empty piece of land into a useful public space.

Maya usually helps water the plants and remove weeds. She especially
enjoys working with the tomato plants because her family uses the
tomatoes in many meals. Other volunteers grow beans, carrots, herbs,
and flowers.

The garden provides more than fresh food. It gives neighbors a place
to meet and work together. Some of the vegetables are also donated
to a local food bank. Maya believes the garden has made her
neighborhood friendlier and more beautiful.
""".strip(),

        "questions": [

            # ------------------------------------------------
            # DETAIL / EXPLICIT INFORMATION
            # Questions 1-4
            # ------------------------------------------------

            {
                "id": 1,
                "question":
                    "When does Maya usually visit the community garden?",
                "options": {
                    "A": "Every morning",
                    "B": "Every Saturday morning",
                    "C": "Every Sunday evening",
                    "D": "Once a month"
                },
                "answer": "B",
                "type": "Detail / Explicit Information"
            },

            {
                "id": 2,
                "question":
                    "What does Maya usually do at the garden?",
                "options": {
                    "A": "Water plants and remove weeds",
                    "B": "Sell vegetables",
                    "C": "Teach gardening classes",
                    "D": "Build garden fences"
                },
                "answer": "A",
                "type": "Detail / Explicit Information"
            },

            {
                "id": 3,
                "question":
                    "Why does Maya especially enjoy working with "
                    "the tomato plants?",
                "options": {
                    "A": "They are the easiest plants to grow",
                    "B": "She sells the tomatoes",
                    "C": "Her family uses tomatoes in many meals",
                    "D": "They are the only plants in the garden"
                },
                "answer": "C",
                "type": "Detail / Explicit Information"
            },

            {
                "id": 4,
                "question":
                    "Where are some vegetables from the garden donated?",
                "options": {
                    "A": "A local restaurant",
                    "B": "A local food bank",
                    "C": "A school cafeteria",
                    "D": "A grocery store"
                },
                "answer": "B",
                "type": "Detail / Explicit Information"
            },


            # ------------------------------------------------
            # MAIN IDEA
            # Questions 5-8
            # ------------------------------------------------

            {
                "id": 5,
                "question":
                    "What is the main idea of the passage?",
                "options": {
                    "A":
                        "A community garden can provide food and "
                        "bring neighbors together",
                    "B":
                        "Growing tomatoes is difficult",
                    "C":
                        "Maya wants to become a professional farmer",
                    "D":
                        "Food banks should grow their own vegetables"
                },
                "answer": "A",
                "type": "Main Idea"
            },

            {
                "id": 6,
                "question":
                    "What is the main point of the second paragraph?",
                "options": {
                    "A":
                        "Maya and other volunteers care for "
                        "different plants",
                    "B":
                        "Maya works alone in the garden",
                    "C":
                        "Only tomatoes are grown in the garden",
                    "D":
                        "The garden is closed on Saturdays"
                },
                "answer": "A",
                "type": "Main Idea"
            },

            {
                "id": 7,
                "question":
                    "What is the main point of the final paragraph?",
                "options": {
                    "A":
                        "The garden provides benefits beyond fresh food",
                    "B":
                        "The garden produces too many vegetables",
                    "C":
                        "Neighbors do not enjoy working together",
                    "D":
                        "Maya wants the garden to become larger"
                },
                "answer": "A",
                "type": "Main Idea"
            },

            {
                "id": 8,
                "question":
                    "Which title best represents the passage?",
                "options": {
                    "A": "Problems With Growing Tomatoes",
                    "B": "The Benefits of a Community Garden",
                    "C": "How to Sell Fresh Vegetables",
                    "D": "Maya's Favorite Saturday Meal"
                },
                "answer": "B",
                "type": "Main Idea"
            },


            # ------------------------------------------------
            # INFERENCE
            # Questions 9-12
            # ------------------------------------------------

            {
                "id": 9,
                "question":
                    "What can we infer about the people who created "
                    "the garden?",
                "options": {
                    "A":
                        "They wanted to leave the neighborhood",
                    "B":
                        "They wanted to make useful use of empty land",
                    "C":
                        "They did not like vegetables",
                    "D":
                        "They were all professional farmers"
                },
                "answer": "B",
                "type": "Inference"
            },

            {
                "id": 10,
                "question":
                    "What can we infer about Maya's attitude "
                    "toward the garden?",
                "options": {
                    "A":
                        "She enjoys participating in the garden",
                    "B":
                        "She wants the garden to close",
                    "C":
                        "She dislikes working with plants",
                    "D":
                        "She only visits because she is required to"
                },
                "answer": "A",
                "type": "Inference"
            },

            {
                "id": 11,
                "question":
                    "Why might the garden make the neighborhood friendlier?",
                "options": {
                    "A":
                        "It gives neighbors opportunities to meet "
                        "and work together",
                    "B":
                        "It prevents neighbors from talking",
                    "C":
                        "It requires everyone to buy vegetables",
                    "D":
                        "It replaces other public spaces"
                },
                "answer": "A",
                "type": "Inference"
            },

            {
                "id": 12,
                "question":
                    "What can we infer about the overall effect "
                    "of the garden on the neighborhood?",
                "options": {
                    "A":
                        "It has had a positive effect",
                    "B":
                        "It has caused residents to move away",
                    "C":
                        "It has reduced community cooperation",
                    "D":
                        "It has made the area less useful"
                },
                "answer": "A",
                "type": "Inference"
            },


            # ------------------------------------------------
            # VOCABULARY IN CONTEXT
            # Questions 13-16
            # ------------------------------------------------

            {
                "id": 13,
                "question":
                    "In the passage, what does the word 'donated' "
                    "most nearly mean?",
                "options": {
                    "A": "Sold for a high price",
                    "B": "Thrown away",
                    "C": "Given to help others",
                    "D": "Planted again"
                },
                "answer": "C",
                "type": "Vocabulary in Context"
            },

            {
                "id": 14,
                "question":
                    "In the passage, what does 'residents' "
                    "most nearly mean?",
                "options": {
                    "A": "People who live in the area",
                    "B": "People visiting from another country",
                    "C": "Professional gardeners",
                    "D": "Local business owners only"
                },
                "answer": "A",
                "type": "Vocabulary in Context"
            },

            {
                "id": 15,
                "question":
                    "In the passage, what does 'volunteers' "
                    "most nearly mean?",
                "options": {
                    "A": "People who choose to help",
                    "B": "People who are forced to work",
                    "C": "People who purchase vegetables",
                    "D": "People who own farms"
                },
                "answer": "A",
                "type": "Vocabulary in Context"
            },

            {
                "id": 16,
                "question":
                    "In the passage, what does 'public space' "
                    "most nearly mean?",
                "options": {
                    "A":
                        "A place available for community use",
                    "B":
                        "A privately owned bedroom",
                    "C":
                        "An area that nobody can enter",
                    "D":
                        "A private company office"
                },
                "answer": "A",
                "type": "Vocabulary in Context"
            }
        ]
    },


    # ========================================================
    # ASSESSMENT 2
    # ========================================================

    "A2": {

        "title": "Learning Through Technology",

        "passage": """
Many schools use digital technology as part of everyday learning.
Students may use computers to conduct research, complete assignments,
or communicate with their teachers. Digital tools can also give
students access to videos, simulations, and other learning resources.

However, technology does not automatically improve learning. Students
can become distracted if devices are used for entertainment during
class. Teachers therefore need to decide when technology supports a
learning goal and when a traditional method may be more effective.

When used carefully, technology can provide students with additional
ways to explore information and practice new skills. The most
important factor is not simply having technology available, but using
it for a clear educational purpose.
""".strip(),

        "questions": [

            # ------------------------------------------------
            # DETAIL / EXPLICIT INFORMATION
            # Questions 1-4
            # ------------------------------------------------

            {
                "id": 1,
                "question":
                    "According to the passage, what can students "
                    "use computers to do?",
                "options": {
                    "A": "Only play games",
                    "B": "Conduct research and complete assignments",
                    "C": "Replace their teachers",
                    "D": "Avoid classroom activities"
                },
                "answer": "B",
                "type": "Detail / Explicit Information"
            },

            {
                "id": 2,
                "question":
                    "What problem with technology is mentioned "
                    "in the passage?",
                "options": {
                    "A":
                        "Computers cannot display videos",
                    "B":
                        "Teachers cannot use computers",
                    "C":
                        "Students may become distracted",
                    "D":
                        "Technology cannot provide information"
                },
                "answer": "C",
                "type": "Detail / Explicit Information"
            },

            {
                "id": 3,
                "question":
                    "Which learning resources are mentioned as being "
                    "available through digital tools?",
                "options": {
                    "A":
                        "Videos and simulations",
                    "B":
                        "Only printed textbooks",
                    "C":
                        "Sports equipment",
                    "D":
                        "School transportation"
                },
                "answer": "A",
                "type": "Detail / Explicit Information"
            },

            {
                "id": 4,
                "question":
                    "According to the passage, who needs to decide "
                    "when technology supports a learning goal?",
                "options": {
                    "A": "Parents only",
                    "B": "Students only",
                    "C": "Teachers",
                    "D": "Computer companies"
                },
                "answer": "C",
                "type": "Detail / Explicit Information"
            },


            # ------------------------------------------------
            # MAIN IDEA
            # Questions 5-8
            # ------------------------------------------------

            {
                "id": 5,
                "question":
                    "What is the main idea of the passage?",
                "options": {
                    "A":
                        "Schools should stop using computers",
                    "B":
                        "Technology is always better than "
                        "traditional teaching",
                    "C":
                        "Technology can support learning when "
                        "used for appropriate educational purposes",
                    "D":
                        "Students should only learn through videos"
                },
                "answer": "C",
                "type": "Main Idea"
            },

            {
                "id": 6,
                "question":
                    "What is the main point of the second paragraph?",
                "options": {
                    "A":
                        "Technology should always replace traditional methods",
                    "B":
                        "Technology can cause problems when it is "
                        "not used carefully",
                    "C":
                        "Students should never use computers",
                    "D":
                        "Entertainment improves classroom learning"
                },
                "answer": "B",
                "type": "Main Idea"
            },

            {
                "id": 7,
                "question":
                    "What is the main point of the final paragraph?",
                "options": {
                    "A":
                        "Technology is useful when connected to "
                        "a clear educational purpose",
                    "B":
                        "Every student needs a new computer",
                    "C":
                        "Schools should remove traditional teaching",
                    "D":
                        "Videos are the most important learning tool"
                },
                "answer": "A",
                "type": "Main Idea"
            },

            {
                "id": 8,
                "question":
                    "Which title best represents the passage?",
                "options": {
                    "A": "Why Schools Should Remove Technology",
                    "B": "Using Technology Purposefully in Learning",
                    "C": "Entertainment in the Classroom",
                    "D": "Replacing Teachers With Computers"
                },
                "answer": "B",
                "type": "Main Idea"
            },


            # ------------------------------------------------
            # INFERENCE
            # Questions 9-12
            # ------------------------------------------------

            {
                "id": 9,
                "question":
                    "What can be inferred about the author's view "
                    "of technology?",
                "options": {
                    "A":
                        "The author completely opposes technology",
                    "B":
                        "The author supports thoughtful rather "
                        "than automatic use of technology",
                    "C":
                        "The author believes teachers are unnecessary",
                    "D":
                        "The author believes entertainment is "
                        "the main purpose of school technology"
                },
                "answer": "B",
                "type": "Inference"
            },

            {
                "id": 10,
                "question":
                    "What can we infer about using technology "
                    "without a clear learning goal?",
                "options": {
                    "A":
                        "It may not improve learning",
                    "B":
                        "It will always improve learning",
                    "C":
                        "It will make teachers unnecessary",
                    "D":
                        "It will automatically improve concentration"
                },
                "answer": "A",
                "type": "Inference"
            },

            {
                "id": 11,
                "question":
                    "What can we infer about traditional teaching methods?",
                "options": {
                    "A":
                        "They may still be more effective in some situations",
                    "B":
                        "They should never be used",
                    "C":
                        "They cannot support learning",
                    "D":
                        "They are only useful for entertainment"
                },
                "answer": "A",
                "type": "Inference"
            },

            {
                "id": 12,
                "question":
                    "What can we infer about responsible technology use "
                    "in education?",
                "options": {
                    "A":
                        "It requires decisions about when and why "
                        "digital tools are used",
                    "B":
                        "It means students should use devices all day",
                    "C":
                        "It requires removing teachers from lessons",
                    "D":
                        "It means avoiding educational goals"
                },
                "answer": "A",
                "type": "Inference"
            },


            # ------------------------------------------------
            # VOCABULARY IN CONTEXT
            # Questions 13-16
            # ------------------------------------------------

            {
                "id": 13,
                "question":
                    "In the passage, what does 'distracted' "
                    "most nearly mean?",
                "options": {
                    "A":
                        "Unable to concentrate on the intended task",
                    "B":
                        "Highly educated",
                    "C":
                        "Physically tired",
                    "D":
                        "Unable to use a computer"
                },
                "answer": "A",
                "type": "Vocabulary in Context"
            },

            {
                "id": 14,
                "question":
                    "In the passage, what does 'conduct research' "
                    "most nearly mean?",
                "options": {
                    "A":
                        "Investigate or study information",
                    "B":
                        "Repair a computer",
                    "C":
                        "Avoid an assignment",
                    "D":
                        "Play an online game"
                },
                "answer": "A",
                "type": "Vocabulary in Context"
            },

            {
                "id": 15,
                "question":
                    "In the passage, what does 'simulations' "
                    "most nearly mean?",
                "options": {
                    "A":
                        "Representations of real situations or processes",
                    "B":
                        "Printed school rules",
                    "C":
                        "Entertainment advertisements",
                    "D":
                        "Classroom furniture"
                },
                "answer": "A",
                "type": "Vocabulary in Context"
            },

            {
                "id": 16,
                "question":
                    "In the passage, what does 'effective' "
                    "most nearly mean?",
                "options": {
                    "A":
                        "Successful in producing the intended result",
                    "B":
                        "Difficult to understand",
                    "C":
                        "Expensive to purchase",
                    "D":
                        "Designed only for entertainment"
                },
                "answer": "A",
                "type": "Vocabulary in Context"
            }
        ]
    },


    # ========================================================
    # ASSESSMENT 3
    # ========================================================

    "A3": {

        "title": "Public Transportation",

        "passage": """
As cities grow, transportation becomes an important challenge.
Large numbers of cars can create traffic congestion, increase air
pollution, and make commuting stressful. For this reason, many cities
invest in buses, trains, and other forms of public transportation.

A reliable public transportation system can allow many people to
travel without using separate cars. It can also help people who do
not own a vehicle reach workplaces, schools, shops, and medical
services.

Public transportation, however, must be convenient if people are
expected to use it regularly. Long waiting times, limited routes, or
unreliable schedules may encourage commuters to continue driving.
Successful systems therefore need to consider both availability and
quality of service.
""".strip(),

        "questions": [

            # ------------------------------------------------
            # DETAIL / EXPLICIT INFORMATION
            # Questions 1-4
            # ------------------------------------------------

            {
                "id": 1,
                "question":
                    "What problems caused by large numbers of cars "
                    "are mentioned?",
                "options": {
                    "A":
                        "Traffic congestion and air pollution",
                    "B":
                        "Lower school attendance",
                    "C":
                        "Fewer medical services",
                    "D":
                        "More public parks"
                },
                "answer": "A",
                "type": "Detail / Explicit Information"
            },

            {
                "id": 2,
                "question":
                    "Who can public transportation especially help "
                    "according to the passage?",
                "options": {
                    "A": "Only tourists",
                    "B": "Only government employees",
                    "C": "People who do not own a vehicle",
                    "D": "Only people living outside cities"
                },
                "answer": "C",
                "type": "Detail / Explicit Information"
            },

            {
                "id": 3,
                "question":
                    "Which forms of public transportation are "
                    "specifically mentioned?",
                "options": {
                    "A": "Buses and trains",
                    "B": "Airplanes and boats",
                    "C": "Bicycles and motorcycles only",
                    "D": "Taxis only"
                },
                "answer": "A",
                "type": "Detail / Explicit Information"
            },

            {
                "id": 4,
                "question":
                    "What problems with public transportation "
                    "may encourage commuters to continue driving?",
                "options": {
                    "A":
                        "Long waiting times, limited routes, "
                        "and unreliable schedules",
                    "B":
                        "Too many schools and shops",
                    "C":
                        "Too many medical services",
                    "D":
                        "Low levels of traffic"
                },
                "answer": "A",
                "type": "Detail / Explicit Information"
            },


            # ------------------------------------------------
            # MAIN IDEA
            # Questions 5-8
            # ------------------------------------------------

            {
                "id": 5,
                "question":
                    "What is the main idea of the passage?",
                "options": {
                    "A":
                        "Cars should be completely prohibited",
                    "B":
                        "Public transportation can help cities but "
                        "must provide convenient service",
                    "C":
                        "Trains are always better than buses",
                    "D":
                        "People should live close to work"
                },
                "answer": "B",
                "type": "Main Idea"
            },

            {
                "id": 6,
                "question":
                    "What is the main point of the first paragraph?",
                "options": {
                    "A":
                        "Growing cities face transportation problems "
                        "that public transportation may help address",
                    "B":
                        "Cities should stop growing",
                    "C":
                        "Cars do not create transportation problems",
                    "D":
                        "Public transportation causes pollution"
                },
                "answer": "A",
                "type": "Main Idea"
            },

            {
                "id": 7,
                "question":
                    "What is the main point of the second paragraph?",
                "options": {
                    "A":
                        "Public transportation can help people reach "
                        "important destinations without using separate cars",
                    "B":
                        "Everyone owns a private vehicle",
                    "C":
                        "People should avoid schools and shops",
                    "D":
                        "Public transportation only benefits tourists"
                },
                "answer": "A",
                "type": "Main Idea"
            },

            {
                "id": 8,
                "question":
                    "Which title best represents the passage?",
                "options": {
                    "A": "Why Everyone Should Buy a Car",
                    "B": "Public Transportation and City Mobility",
                    "C": "The History of Train Stations",
                    "D": "How to Build More Roads"
                },
                "answer": "B",
                "type": "Main Idea"
            },


            # ------------------------------------------------
            # INFERENCE
            # Questions 9-12
            # ------------------------------------------------

            {
                "id": 9,
                "question":
                    "What can we infer about an unreliable bus system?",
                "options": {
                    "A":
                        "It may discourage people from using "
                        "public transportation",
                    "B":
                        "It will eliminate traffic immediately",
                    "C":
                        "Everyone will prefer it to driving",
                    "D":
                        "It will reduce the need for roads"
                },
                "answer": "A",
                "type": "Inference"
            },

            {
                "id": 10,
                "question":
                    "What can we infer about why convenience matters "
                    "for public transportation?",
                "options": {
                    "A":
                        "People may continue driving if public "
                        "transportation is difficult to use",
                    "B":
                        "Convenience makes buses more expensive",
                    "C":
                        "Convenience increases air pollution",
                    "D":
                        "Convenience prevents people from traveling"
                },
                "answer": "A",
                "type": "Inference"
            },

            {
                "id": 11,
                "question":
                    "What can we infer about cities that invest in "
                    "reliable public transportation?",
                "options": {
                    "A":
                        "They may reduce dependence on separate cars",
                    "B":
                        "They want everyone to stop traveling",
                    "C":
                        "They plan to remove workplaces",
                    "D":
                        "They expect traffic congestion to increase"
                },
                "answer": "A",
                "type": "Inference"
            },

            {
                "id": 12,
                "question":
                    "What can we infer about people who do not own cars?",
                "options": {
                    "A":
                        "Reliable public transportation can improve "
                        "their access to important services",
                    "B":
                        "They cannot travel within a city",
                    "C":
                        "They do not need transportation",
                    "D":
                        "They only travel to shops"
                },
                "answer": "A",
                "type": "Inference"
            },


            # ------------------------------------------------
            # VOCABULARY IN CONTEXT
            # Questions 13-16
            # ------------------------------------------------

            {
                "id": 13,
                "question":
                    "In the passage, 'congestion' most nearly means:",
                "options": {
                    "A": "A decrease in population",
                    "B": "Crowding that slows movement",
                    "C": "A type of train",
                    "D": "A transportation ticket"
                },
                "answer": "B",
                "type": "Vocabulary in Context"
            },

            {
                "id": 14,
                "question":
                    "In the passage, what does 'commuting' "
                    "most nearly mean?",
                "options": {
                    "A":
                        "Regular travel between home and another place, "
                        "such as work",
                    "B":
                        "Buying a new vehicle",
                    "C":
                        "Repairing a public bus",
                    "D":
                        "Planning a vacation"
                },
                "answer": "A",
                "type": "Vocabulary in Context"
            },

            {
                "id": 15,
                "question":
                    "In the passage, what does 'reliable' "
                    "most nearly mean?",
                "options": {
                    "A":
                        "Able to be depended on",
                    "B":
                        "Very expensive",
                    "C":
                        "Difficult to find",
                    "D":
                        "Used only occasionally"
                },
                "answer": "A",
                "type": "Vocabulary in Context"
            },

            {
                "id": 16,
                "question":
                    "In the passage, what does 'availability' "
                    "most nearly mean?",
                "options": {
                    "A":
                        "The condition of being accessible or ready for use",
                    "B":
                        "The cost of purchasing a car",
                    "C":
                        "The speed of a train",
                    "D":
                        "The amount of air pollution"
                },
                "answer": "A",
                "type": "Vocabulary in Context"
            }
        ]
    }
}


# ============================================================
# GET AVAILABLE ASSESSMENTS
# ============================================================

def get_assessments():

    results = []

    for assessment_id, assessment in ASSESSMENTS.items():

        results.append(
            {
                "id": assessment_id,
                "title": assessment["title"],
                "question_count": len(
                    assessment["questions"]
                )
            }
        )

    return results


# ============================================================
# GET ONE ASSESSMENT
# ============================================================

def get_assessment(assessment_id):

    assessment_id = assessment_id.upper().strip()

    return ASSESSMENTS.get(
        assessment_id
    )


# ============================================================
# ANALYZE STUDENT ANSWERS
# ============================================================

def analyze_comprehension(
    assessment_id,
    student_answers
):

    assessment_id = assessment_id.upper().strip()

    assessment = get_assessment(
        assessment_id
    )

    if assessment is None:

        raise ValueError(
            f"Unknown assessment ID: {assessment_id}"
        )

    questions = assessment[
        "questions"
    ]


    # --------------------------------------------------------
    # NORMALIZE ANSWERS
    #
    # Accepts:
    # ["A", "B", "C"]
    #
    # or:
    # "A,B,C"
    # --------------------------------------------------------

    if isinstance(
        student_answers,
        str
    ):

        student_answers = [
            answer.strip().upper()
            for answer
            in student_answers.split(",")
            if answer.strip()
        ]

    else:

        student_answers = [
            str(answer).strip().upper()
            for answer
            in student_answers
        ]


    # --------------------------------------------------------
    # VALIDATE NUMBER OF ANSWERS
    # --------------------------------------------------------

    if len(
        student_answers
    ) != len(
        questions
    ):

        raise ValueError(
            f"This assessment contains "
            f"{len(questions)} questions, but "
            f"{len(student_answers)} answers were provided."
        )


    # --------------------------------------------------------
    # VALIDATE ANSWER OPTIONS
    # --------------------------------------------------------

    valid_answers = {
        "A",
        "B",
        "C",
        "D"
    }

    for answer in student_answers:

        if answer not in valid_answers:

            raise ValueError(
                f"Invalid answer '{answer}'. "
                f"Use A, B, C, or D."
            )


    # --------------------------------------------------------
    # SCORE ASSESSMENT
    # --------------------------------------------------------

    correct = 0

    question_results = []

    category_results = {}


    for question, student_answer in zip(
        questions,
        student_answers
    ):

        correct_answer = question[
            "answer"
        ]

        question_type = question[
            "type"
        ]

        is_correct = (
            student_answer
            ==
            correct_answer
        )

        if is_correct:

            correct += 1


        # ----------------------------------------------------
        # CATEGORY TRACKING
        # ----------------------------------------------------

        if question_type not in category_results:

            category_results[
                question_type
            ] = {
                "correct": 0,
                "total": 0
            }

        category_results[
            question_type
        ][
            "total"
        ] += 1

        if is_correct:

            category_results[
                question_type
            ][
                "correct"
            ] += 1


        question_results.append(
            {
                "question_id":
                    question["id"],

                "question":
                    question["question"],

                "type":
                    question_type,

                "student_answer":
                    student_answer,

                "correct_answer":
                    correct_answer,

                "is_correct":
                    is_correct
            }
        )


    # --------------------------------------------------------
    # OVERALL RESULT
    # --------------------------------------------------------

    total = len(
        questions
    )

    accuracy = (
        correct / total * 100
        if total
        else 0
    )


    # --------------------------------------------------------
    # CATEGORY PERCENTAGES
    # --------------------------------------------------------

    category_profile = {}

    for category, values in category_results.items():

        category_accuracy = (
            values["correct"]
            /
            values["total"]
            *
            100
        )

        category_profile[
            category
        ] = {

            "correct":
                values["correct"],

            "total":
                values["total"],

            "accuracy":
                round(
                    category_accuracy,
                    1
                )
        }


    # --------------------------------------------------------
    # DIAGNOSTIC STRENGTHS / NEEDS
    #
    # Each category contains 4 questions:
    #
    # 4/4 = 100% -> potential strength
    # 3/4 = 75%  -> potential strength
    # 2/4 = 50%  -> intermediate
    # 1/4 = 25%  -> needs attention
    # 0/4 = 0%   -> needs attention
    # --------------------------------------------------------

    strengths = []

    needs_attention = []

    for category, values in category_profile.items():

        if values[
            "accuracy"
        ] >= 75:

            strengths.append(
                category
            )

        elif values[
            "accuracy"
        ] < 50:

            needs_attention.append(
                category
            )


    # --------------------------------------------------------
    # OVERALL INTERPRETATION
    # --------------------------------------------------------

    # --------------------------------------------------------
    # OVERALL INTERPRETATION
    #
    # Aligned with the category-level diagnostic logic:
    #
    # >= 75%       -> Strong Performance
    # 50% to <75%  -> Intermediate Performance
    # < 50%        -> Needs Attention
    #
    # These are prototype-level diagnostic thresholds rather than
    # universal reading-comprehension standards.
    # --------------------------------------------------------

    if accuracy >= 75:

        overall_interpretation = (
            "The student demonstrated strong performance "
            "on this reading-comprehension assessment."
        )

    elif accuracy >= 50:

        overall_interpretation = (
            "The student demonstrated intermediate performance "
            "on this reading-comprehension assessment, "
            "with some areas that may benefit from additional practice."
        )

    else:

        overall_interpretation = (
            "The student demonstrated performance that needs attention "
            "on this reading-comprehension assessment."
        )


    # --------------------------------------------------------
    # TEACHER RECOMMENDATIONS
    # --------------------------------------------------------

    recommendations = []

    recommendation_map = {

        "Detail / Explicit Information":
            (
                "Practice locating information that is "
                "directly stated in a reading passage."
            ),

        "Main Idea":
            (
                "Practice identifying the central idea "
                "and distinguishing it from supporting details."
            ),

        "Inference":
            (
                "Practice using evidence from the passage "
                "to make reasonable inferences."
            ),

        "Vocabulary in Context":
            (
                "Practice determining word meaning from "
                "the surrounding sentence and passage context."
            )
    }

    for category in needs_attention:

        if category in recommendation_map:

            recommendations.append(
                recommendation_map[
                    category
                ]
            )


    # --------------------------------------------------------
    # RETURN STRUCTURED RESULT
    # --------------------------------------------------------

    return {

        "assessment_id":
            assessment_id,

        "assessment_title":
            assessment["title"],

        "question_count":
            total,

        "correct":
            correct,

        "incorrect":
            total - correct,

        "accuracy":
            round(
                accuracy,
                1
            ),

        "question_results":
            question_results,

        "category_profile":
            category_profile,

        "strengths":
            strengths,

        "needs_attention":
            needs_attention,

        "overall_interpretation":
            overall_interpretation,

        "recommendations":
            recommendations,

        "evidence_note":
            (
                "Each comprehension dimension is represented by "
                "four questions in the current prototype. "
                "Category-level results provide stronger evidence "
                "than the earlier single-question design but should "
                "still be interpreted as assessment-specific evidence."
            )
    }