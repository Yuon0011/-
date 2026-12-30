"""以原请求的约束复核手动路线。预览不写入状态，也不重新搜索未编辑的站点。"""

from dataclasses import replace
from itertools import islice, permutations

from .alns import evaluate_order
from .planner import _build_problem, _plan_from_solution
from .service import _parse_request, _response


def _closed_stop(problem, order, closed):
    """仅替换关闭的站点。相同类型可选站按最低分、平均分和费用排序。"""
    if not isinstance(closed, str) or closed not in order:
        raise ValueError("请从原路线选择闭馆地点")
    if closed in problem.required:
        raise ValueError("闭馆站点为必去地点，请与成员协商后再调整必去条件")
    index = order.index(closed)
    kinds = {c.place.id: c.place.kind for c in problem.candidates}
    before, after = order[:index], order[index+1:]
    alternatives = []
    for candidate, kind in kinds.items():
        if kind != kinds[closed] or candidate in order or candidate in problem.excluded:
            continue
        solution = evaluate_order(problem, [*before, candidate, *after])
        if solution:
            alternatives.append(solution)
    if not alternatives:
        return evaluate_order(problem, before + after)
    return max(alternatives, key=lambda s: (s.evaluation.min_satisfaction,
                                            s.evaluation.mean_satisfaction,
                                            -s.evaluation.total_cost))


def remaining(problem, order, progress, closed):
    """Keep the visited prefix and start the remaining leg from the last completed POI."""
    if not isinstance(progress, dict):
        raise ValueError("progress 必须为对象")
    done, now = progress.get("completed"), progress.get("now")
    starts = progress.get("starts")
    if (not isinstance(done, list) or order[:len(done)] != done or len(done) >= len(order)
            or not isinstance(starts, list) or len(starts) != len(done)
            or any(type(t) is not int or not 0 <= t <= 1440 for t in starts)
            or type(now) is not int or not problem.start_time <= now <= 1440):
        raise ValueError("请锁定原路线开头已完成的站点，至少保留一站，检查当前时间")
    if closed is not None and not isinstance(closed, str):
        raise ValueError("关闭站点 ID 无效")
    if closed in done:
        raise ValueError("已完成站点不能关闭")
    frozen = dict(zip(done, starts))
    stops = {p.id: p for p in problem.places}
    last = done[-1] if done else problem.start_id
    if done and now < starts[-1] + stops[last].duration:
        raise ValueError("当前时间早于已完成站点的离开时间")
    # Wait at the next stop until an actual departure at now could have reached it.
    location = progress.get("location") or last
    if not isinstance(location, str) or location not in {*stops, problem.start_id}:
        raise ValueError("当前位置不在交通矩阵中")
    booked = progress.get("booked", {})
    if not isinstance(booked, dict) or not set(booked) <= set(order) or closed in booked:
        raise ValueError("预约站不可移除或替换")
    windows = []
    for p in problem.places:
        start = booked.get(p.id)
        if p.id in booked:
            if type(start) is not int or not p.opens <= start <= p.closes-p.duration:
                raise ValueError("预约时间无效")
            p = replace(p, opens=start, closes=start+p.duration)
        windows.append(replace(p, opens=max(p.opens, frozen.get(p.id, 0))))
    adjusted = tuple(windows)
    times, costs = dict(problem.travel_times), dict(problem.travel_costs)
    for node in stops:
        if node not in frozen:
            times[last,node] = 0 if location == node else problem.travel_times[location,node]
            costs[last,node] = 0 if location == node else problem.travel_costs[location,node]
    problem = replace(problem, travel_times=times, travel_costs=costs)
    tail = order[len(done):]
    candidates = permutations(tail) if progress.get("optimize") and not closed else [tail]
    best = None
    for suffix in islice(candidates, 720):
        first = suffix[0]
        # All possible replacements for the first stop must also observe the delay.
        timed = tuple(replace(p, opens=max(p.opens, now + problem.travel_times[last, p.id]))
                      if p.id not in frozen and (p.id == first or first == closed) else p
                      for p in adjusted)
        current = replace(problem, places=timed)
        sequence = done + list(suffix)
        sol = (_closed_stop(current, sequence, closed) if closed is not None
               else evaluate_order(current, sequence))
        if not sol:
            continue
        rank = (sol.evaluation.travel_time + sol.evaluation.waiting_time, sol.evaluation.total_cost)
        if best is None or rank < best[0]:
            best = rank, sol, current
    if best is None:
        return None, problem
    return best[1], best[2]


def preview_route_json(payload):
    try:
        request, metadata = _parse_request(payload)
        problem, _ = _build_problem(request)
        order = payload.get("order")
        if not isinstance(order, list) or not order or not all(isinstance(i, str) for i in order):
            raise ValueError("order 必须是非空的地点 ID 数组")
        if len(set(order)) != len(order) or not set(order) <= {p.id for p in request.places}:
            raise ValueError("请移除重复地点或未知地点")
        if not set(request.required) <= set(order):
            raise ValueError("调整后遗漏必去地点，请先与团队协商")
        if set(request.excluded) & set(order):
            raise ValueError("调整后包含已排除地点")
        closed = payload.get("closedPlaceId")
        if "progress" in payload:
            if not isinstance(payload["progress"], dict):
                raise ValueError("progress 必须为对象")
            paid = payload["progress"].get("extraPaid", 0)
            if type(paid) is not int or not 0 <= paid <= problem.budget:
                raise ValueError("额外已付金额超出预算或格式错误")
            problem = replace(problem, budget=problem.budget-paid)
            solution, problem = remaining(problem, order, payload["progress"], closed)
        else:
            solution = (_closed_stop(problem, order, closed) if closed is not None
                        else evaluate_order(problem, order))
        if solution is None:
            return {"success": False, "error": {
                "code": "ORDER_INFEASIBLE",
                "message": "此顺序不可行，请核对门票与交通费、营业时间、返程截止和最低景点或餐厅数量。原路线已保留。"}}
        plan = _plan_from_solution(solution, (solution,), problem, method="manual",
                                   objective=metadata["options"]["objective"])
        result = _response(plan, request, metadata)
        result["recommendation_reasons"] = ["按指定顺序重新核对每站时间、交通费、团队预算与地点约束。"]
        if "progress" in payload:
            result["costs"]["extraPaid"] = paid
            result["costs"]["total"] += paid
            budget = result["constraints"]["budget"]
            budget["used"] += paid
            budget["remaining"] -= paid
            progress = payload["progress"]
            if [v.start for v in plan.visits[:len(progress["completed"])]] != progress["starts"]:
                raise ValueError("已完成站点时间与原路线不一致")
            result["progress"] = {**progress, "optimize": False}
            result["recommendation_reasons"] = ["已锁定完成站点；延误计入等待，保留原票价与交通费。"]
        if closed is not None:
            inserted = next((i for i in solution.order if i not in order), None)
            result["change"] = {"closedPlaceId": closed, "replacementId": inserted}
            result["recommendation_reasons"] = [
                "仅替换闭馆站点，同类候选优先照顾最低满意度，其余站点顺序保留。"
                if inserted else "没有可行的同类替代点，已跳过该站并复核剩余路线。"]
        return result
    except ValueError as exc:
        return {"success": False, "error": {"code": "INVALID_REQUEST", "message": str(exc)}}
