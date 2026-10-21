// @vitest-environment jsdom
import React from 'react';
import {describe,it,expect,beforeEach,vi} from 'vitest';
import {renderToStaticMarkup} from 'react-dom/server';
import {percent,trendFor,matchesState} from '../lib/learnerView';
import {MasteryTrendChart,ConceptBars} from '../components/ui/Charts';
import {useXenoSession} from '../store/xenoSession';
describe('Evidence presentation',()=>{
 it('unknown is not zero performance',()=>{expect(percent(null)).toBe('Not yet observed');expect(percent(0)).toBe('0%');expect(matchesState({mastery:null,status:'unknown'},'needs practice')).toBe(false)});
 it('empty charts contain no synthetic scores',()=>{const html=renderToStaticMarkup(<MasteryTrendChart/>);expect(html).toContain('No recorded observations');expect(html).not.toContain('<svg')});
 it('history stays within one concept and preserves evidence links',()=>{expect(trendFor([{concept:'a',mastery:.5,at:'2026-01-01',evidence_id:3},{concept:'b',mastery:1,at:'2026-01-02'}],'a')).toEqual([expect.objectContaining({value:50,evidenceId:3})])});
 it('unknown bars have no made-up progress',()=>{expect(renderToStaticMarkup(<ConceptBars items={[{name:'Unseen',mastery:null}]}/>)).toContain('Not yet observed')});
 it('session reset removes another learner’s context',()=>{useXenoSession.setState({conversationId:14,liveMeta:{evidence_ids:[3]}});useXenoSession.getState().reset();expect(useXenoSession.getState().conversationId).toBeNull();expect(useXenoSession.getState().liveMeta).toBeNull();expect(sessionStorage.getItem('xeno-learning-session')).toBeNull()});
});

import {LearningIntelligence} from '../components/learning/LearningIntelligence';
it('learning plan keeps a prerequisite focus separate from the learner goal',()=>{
 const html=renderToStaticMarkup(<LearningIntelligence meta={{engine_metadata:{planner:{target_concept:'linear-equations',focus_concept:'distributive-property',selected_action:'REPAIR_MISCONCEPTION',reason:'Your checked expansion missed the second term.',learner_state_summary:'Two correct equations; one incorrect expansion.',evidence_needed:'A different independent expansion.',minutes_remaining:15}}}}/>);
 expect(html).toContain('linear equations');expect(html).toContain('distributive property');
 expect(html).toContain('Your learning goal remains the same');expect(html).toContain('15 minutes');
 expect(html).toContain('One correct answer does not establish mastery');expect(html).not.toContain('%');
});
