import { Atom } from '@effect-atom/atom-react'
import { Effect } from 'effect'
import { ApiClientService } from '@/integrations/api/http'
import {
  type AuthSession,
  type AuthUser,
  getStoredSession,
  loginWithPassword,
  logoutSession,
  onAuthChange,
  registerWithPassword,
} from '@/lib/auth-client'

export const currentUserAtom = Atom.make(
  Effect.gen(function* () {
    const { apiClient } = yield* ApiClientService
    const resp = yield* apiClient.getCurrentUserInfoApiV1AuthMeGet()

    const name = resp.name?.trim() ?? resp.email?.split('@')[0] ?? 'User'

    const initials = name
      .split(' ')
      .map((n: string) => n[0])
      .join('')
      .toUpperCase()
      .slice(0, 2)

    return {
      ...resp,
      name,
      initials,
    }
  }).pipe(Effect.provide(ApiClientService.Default)),
).pipe(Atom.keepAlive)

export const authAtom: Atom.Atom<{
  session: AuthSession | null
  user: AuthUser | null
}> = Atom.make((get) => {
  const initial = getStoredSession()
  const unsubscribe = onAuthChange((session) => {
    get.setSelf({ session, user: session?.user ?? null })
  })

  get.addFinalizer(() => unsubscribe())

  return { session: initial, user: initial?.user ?? null }
})

export const isAuthenticatedAtom = Atom.make((get) => {
  const auth = get(authAtom)
  return !!auth.session && !!auth.user
})

type SignInPayload = {
  readonly type: 'password'
  readonly email: string
  readonly password: string
}

export const signInAtom = Atom.fn(
  Effect.fn(function* (payload: SignInPayload) {
    yield* Effect.promise(() => loginWithPassword(payload.email, payload.password))
  }),
)

export const signUpAtom = Atom.fn(
  Effect.fn(function* (payload: {
    email: string
    password: string
    name?: string
  }) {
    yield* Effect.promise(() =>
      registerWithPassword(payload.email, payload.password, payload.name),
    )
  }),
)

export const signOutAtom = Atom.fn(
  Effect.fn(function* () {
    yield* Effect.sync(() => logoutSession())
  }),
)
