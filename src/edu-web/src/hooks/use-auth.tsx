import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useAtomValue } from '@effect-atom/atom-react'
import { authAtom } from '@/data-acess/auth'
import {
  getAccessToken as getStoredAccessToken,
  loginWithPassword,
  logoutSession,
  registerWithPassword,
} from '@/lib/auth-client'

export const useAuth = () => {
  const { session, user } = useAtomValue(authAtom)
  const queryClient = useQueryClient()

  const loginMutation = useMutation({
    mutationFn: async ({
      email,
      password,
    }: {
      email: string
      password?: string
    }) => {
      if (!password) {
        throw new Error('Password is required')
      }
      return loginWithPassword(email, password)
    },
    onSuccess: () => {
      queryClient.invalidateQueries()
    },
    onError: (error) => {
      console.error('Login failed:', error)
    },
  })

  const signUpMutation = useMutation({
    mutationFn: async ({
      email,
      password,
      name,
    }: {
      email: string
      password: string
      name?: string
    }) => {
      return registerWithPassword(email, password, name)
    },
    onSuccess: () => {
      queryClient.invalidateQueries()
    },
    onError: (error) => {
      console.error('Sign up failed:', error)
    },
  })

  const logoutMutation = useMutation({
    mutationFn: async () => {
      logoutSession()
    },
    onSuccess: () => {
      queryClient.clear()
      window.location.assign('/sign-in')
    },
    onError: (error) => {
      console.error('Logout failed:', error)
    },
  })

  const getAccessToken = async () => getStoredAccessToken()

  return {
    isAuthenticated: !!session && !!user,
    session,
    user,
    login: loginMutation.mutate,
    signUp: signUpMutation.mutate,
    logout: logoutMutation.mutate,
    getAccessToken,
    isLoading:
      loginMutation.isPending ||
      logoutMutation.isPending ||
      signUpMutation.isPending,
    loginError: loginMutation.error,
    logoutError: logoutMutation.error,
    signUpError: signUpMutation.error,
  }
}
