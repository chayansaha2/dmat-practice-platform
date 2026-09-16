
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
with completed as (
    select count(distinct p.question_id)::integer as total
    from public.user_question_progress p
    join public.questions q
      on q.id = p.question_id
    where p.user_id = auth.uid()
      and p_category = q.category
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
    from completed
),

bank as (
    select
        q.id,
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
    select bank.id
    from bank
    cross join unlock u
    where bank.bank_position <= u.unlocked
),

unseen as (
    select
        pool.id,
        1 as priority,
        random() as rnd
    from pool
    left join public.user_question_progress p
      on p.user_id = auth.uid()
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
      on p.user_id = auth.uid()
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

select id as question_id
from combined
order by priority, rnd
limit greatest(p_count, 1);

$$;

revoke all on function public.get_practice_question_ids(
    uuid,
    text,
    text,
    integer
) from public;

grant execute on function public.get_practice_question_ids(
    uuid,
    text,
    text,
    integer
) to authenticated;
