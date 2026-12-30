import { route, type Env } from "./router";

export { RestaurantHub } from "./hub";

export default {
  fetch: (request: Request, env: Env) => route(request, env),
};
