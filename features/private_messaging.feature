Feature: Private messaging between students and accepted tutors
  Students and tutors can coordinate through a conversation tied to an
  accepted tutoring application. Other users must not be able to access it.

  Scenario: Student and accepted tutor exchange messages
    Given a student has accepted a tutor's application for a tutoring request
    And the student is signed in
    When the student sends "Can we meet after class?" in the conversation
    And the tutor signs in and opens the same conversation
    Then the tutor sees "Can we meet after class?"
    When the tutor replies "Yes, that works for me."
    And the student opens the conversation
    Then the student sees "Yes, that works for me."

  Scenario: Pending application cannot start a conversation
    Given a tutor has a pending application for a student's tutoring request
    When the tutor tries to open the conversation
    Then access to the conversation is denied
    And no message is created

  Scenario: Unrelated user cannot view or send messages
    Given a student and tutor have an accepted application
    And an unrelated user is signed in
    When the unrelated user tries to open their conversation
    Then access to the conversation is denied
    When the unrelated user tries to send a message
    Then the message is not created

  Scenario: Student can send a message using a freshly loaded form
    Given a student has an accepted tutoring application conversation
    And the student has signed in since the conversation form was last loaded
    When the student reloads the conversation
    And the student sends "I would like to discuss the schedule."
    Then the message is added to the conversation
    And the request is not rejected for an invalid CSRF token