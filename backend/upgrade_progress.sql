
-- ============================================================
-- dMAT PRACTICE PROGRESS + UNLOCK SYSTEM
-- ============================================================

create table if not exists public.user_question_progress (
    user_id uuid not null references auth.users(id) on delete cascade,
    question_id uuid not null references public.questions(id) on delete cascade,

    times_seen integer not null default 0,
    times_answered integer not null default 0,
    times_correct integer not null default 0,

    last_seen_at timestamptz,
    last_answered_at timestamptz,

    primary key (user_id, question_id),

    constraint progress_times_seen_nonnegative
        check (times_seen >= 0),

    constraint progress_times_answered_nonnegative
        check (times_answered >= 0),

    constraint progress_times_correct_nonnegative
        check (times_correct >= 0),

    constraint progress_correct_not_above_answered
        check (times_correct <= times_answered)
);

create index if not exists idx_uqp_user_question
on public.user_question_progress(user_id, question_id);

create index if not exists idx_uqp_user_last_seen
on public.user_question_progress(user_id, last_seen_at);

create index if not exists idx_uqp_user_category
on public.user_question_progress(user_id, question_id);

alter table public.user_question_progress enable row level security;

drop policy if exists "Users can view own question progress"
on public.user_question_progress;

create policy "Users can view own question progress"
on public.user_question_progress
for select
to authenticated
using (auth.uid() = user_id);


-- ============================================================
-- FAST QUESTION SELECTION RPC
-- ============================================================

create or replace function public.get_practice_question_ids(
    p_user_id uuid,
    p_category text,
    p_difficulty text default null,
    p_count integer default 10
)
returns table(question_id uuid)
language sql
security definer
set search_path = public
as $$
with answered_count as (
    select count(*)::integer as total
    from public.user_question_progress p
    join public.questions q
      on q.id = p.question_id
    where p.user_id = p_user_id
      and q.category = p_category
      and q.validation_status = 'verified'
      and q.is_active = true
      and p.times_answered > 0
),

unlock as (
    select
        case
            when total < 100 then 100
            when total < 500 then 500
            when total < 1000 then 1000
            else 5000
        end as unlocked
    from answered_count
),

ranked as (
    select
        q.id,
        q.created_at,
        row_number() over (
            order by q.created_at asc, q.id asc
        ) as bank_position
    from public.questions q
    cross join unlock u
    where q.category = p_category
      and q.validation_status = 'verified'
      and q.is_active = true
      and (
          p_difficulty is null
          or q.difficulty = p_difficulty
      )
),

pool as (
    select r.*
    from ranked r
    cross join unlock u
    where r.bank_position <= u.unlocked
),

unseen as (
    select
        pool.id,
        1 as priority,
        random() as rnd
    from pool
    left join public.user_question_progress p
      on p.user_id = p_user_id
     and p.question_id = pool.id
    where coalesce(p.times_seen, 0) = 0
),

weak as (
    select
        pool.id,
        2 as priority,
        random() as rnd
    from pool
    left join public.user_question_progress p
      on p.user_id = p_user_id
     and p.question_id = pool.id
    where coalesce(p.times_seen, 0) > 0
      and coalesce(p.times_correct, 0) < greatest(
          coalesce(p.times_answered, 0),
          1
      )
),

combined as (
    select id, priority, rnd from unseen
    union all
    select id, priority, rnd from weak
)

select
    id as question_id
from combined
order by priority asc, rnd
limit greatest(p_count, 1);

$$;


-- ============================================================
-- FAST BANK COUNTS
-- ============================================================

create or replace function public.get_question_bank_stats()
returns table(
    category text,
    total bigint,
    easy bigint,
    medium bigint,
    hard bigint
)
language sql
security definer
set search_path = public
as $$
select
    q.category,
    count(*)::bigint as total,
    count(*) filter (where q.difficulty = 'easy')::bigint,
    count(*) filter (where q.difficulty = 'medium')::bigint,
    count(*) filter (where q.difficulty = 'hard')::bigint
from public.questions q
where q.validation_status = 'verified'
  and q.is_active = true
group by q.category
order by q.category;
$$;


-- ============================================================
-- GRANTS
-- ============================================================

grant execute on function public.get_practice_question_ids(
    uuid,
    text,
    text,
    integer
) to authenticated;

grant execute on function public.get_question_bank_stats()
to authenticated;
