# Sample Teaching Package

## Title
Introduction to Sequence Models for NLP

## Audience and Duration
Audience: beginner NLP students  
Duration: 90 minutes

## Slide-Grounded Summary
- [slides] The lecture introduces sequence modeling, token-level prediction, and recurrent processing.
- [slides] Core concepts include hidden states, language modeling, encoder-decoder structure, and evaluation.
- [inference] Students should be comfortable with probability, vectors, and basic neural networks before the lecture.

## Main Concepts and Prerequisites
Main concepts: tokens, context, hidden state, language model objective, sequence-to-sequence learning, evaluation.  
Prerequisites: probability basics, vector representations, train/validation split, neural network training loop.

## Learning Objectives
By the end of the lecture, students should be able to:
- Explain why NLP tasks often need sequence-aware models.
- Describe how hidden state carries context across tokens.
- Identify inputs, outputs, and objectives for language modeling.
- Design a small exercise for evaluating next-token predictions.

## Timed Teaching Plan
- 0-10 min: Motivation and examples from the slides.
- 10-25 min: Sequence modeling vocabulary and notation.
- 25-45 min: Walk through hidden-state updates.
- 45-60 min: Language modeling objective with a short worked example.
- 60-75 min: Student exercise and discussion.
- 75-90 min: Recap, common mistakes, and questions.

## Exercise
Give students a short sentence prefix and three candidate next tokens. Ask them to rank the candidates and explain what context clues they used. A strong answer connects token choice to prior context and mentions that a trained model estimates probabilities rather than using a fixed rule.

## Useful Links
- Stanford CS224N notes: useful for broader sequence-model context.
- The Illustrated Transformer: useful for connecting older sequence models to attention.
- Hugging Face NLP course: useful for practical model examples.

## Grounding Check
- Sequence tasks need context: [slides]
- Hidden states summarize previous tokens: [slides]
- Prerequisite list: [inference]
- External readings: [web]

## Email Body
Dear instructor,

Please find attached a generated 90-minute teaching package for the uploaded NLP lecture slides. It includes objectives, a timed plan, an exercise, supporting resources, and a grounding check.

Best regards,
Teaching Assistant Bot
