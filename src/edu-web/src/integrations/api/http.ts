import * as HttpClientRequest from '@effect/platform/HttpClientRequest'
import * as HttpClient from '@effect/platform/HttpClient'
import * as FetchHttpClient from '@effect/platform/FetchHttpClient'
import * as Effect from 'effect/Effect'
import { getAccessTokenEffect, getApiBaseUrl } from '@/lib/auth-client'
import * as ApiClient from '@/integrations/api/client'
import { NetworkMonitor } from '@/lib/network-monitor'

export class ApiClientService extends Effect.Service<ApiClientService>()(
  'ApiClientService',
  {
    dependencies: [FetchHttpClient.layer, NetworkMonitor.Default],
    scoped: Effect.gen(function* () {
      const client = yield* HttpClient.HttpClient
      const baseUrl = getApiBaseUrl()

      const httpClient = client.pipe(
        HttpClient.mapRequestEffect(
          Effect.fn(function* (r) {
            const token = yield* getAccessTokenEffect
            let req = baseUrl ? r.pipe(HttpClientRequest.prependUrl(baseUrl)) : r
            if (token) {
              req = req.pipe(
                HttpClientRequest.setHeaders({
                  Authorization: `Bearer ${token}`,
                }),
              )
            }
            return req
          }),
        ),
      )

      const apiClient = ApiClient.make(httpClient, {
        transformClient: Effect.fn(function* (c) {
          const token = yield* getAccessTokenEffect
          return c.pipe(
            HttpClient.mapRequest((r) =>
              token
                ? r.pipe(
                    HttpClientRequest.setHeaders({
                      Authorization: `Bearer ${token}`,
                    }),
                  )
                : r,
            ),
          )
        }),
      })

      return {
        httpClient,
        apiClient,
      }
    }),
  },
) {}
