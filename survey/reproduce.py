"""Rebuild every result file in results/ from data/ (a few seconds, standard library only, no internet).

Run: python -m survey.reproduce
"""
import runpy

STEPS = ['search', 'screening', 'analysis', 'quality', 'numbers', 'agreement', 'recall', 'datasets', 'sensitivity', 'supplement']

if __name__ == '__main__':
    for s in STEPS:
        print(f'== survey.{s}')
        runpy.run_module(f'survey.{s}', run_name='__main__')
